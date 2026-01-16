"""
시스템 리소스 실시간 모니터링 웹 애플리케이션
"""
import os
import threading
import time
import logging
from datetime import datetime
from logging.handlers import RotatingFileHandler
from flask import Flask, render_template, jsonify, send_file
from flask_socketio import SocketIO, emit
from werkzeug.utils import secure_filename

import config
from monitors import SystemCollector
from reports import PDFReportGenerator

# Flask 앱 초기화
app = Flask(__name__)
app.config['SECRET_KEY'] = config.SECRET_KEY

# 로깅 설정
def setup_logging():
    """로깅 시스템 초기화"""
    log_level = getattr(logging, config.LOG_LEVEL.upper(), logging.INFO)

    # 기본 로거 설정
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # 파일 핸들러 추가
    file_handler = RotatingFileHandler(
        config.LOG_FILE,
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=5,
        encoding='utf-8'
    )
    file_handler.setLevel(log_level)
    file_formatter = logging.Formatter(
        '%(asctime)s [%(levelname)s] %(name)s: %(message)s'
    )
    file_handler.setFormatter(file_formatter)

    # Flask 앱 로거에 핸들러 추가
    app.logger.addHandler(file_handler)
    app.logger.setLevel(log_level)

    return logging.getLogger(__name__)

logger = setup_logging()

# SocketIO 초기화
socketio = SocketIO(app, cors_allowed_origins=config.CORS_ALLOWED_ORIGINS, async_mode='threading')

# 시스템 수집기 초기화
collector = SystemCollector(history_duration=config.HISTORY_DURATION)

# PDF 생성기 초기화
pdf_generator = PDFReportGenerator(config.PDF_OUTPUT_DIR)

# PDF 생성 상태 (Lock으로 동시성 제어)
pdf_status_lock = threading.Lock()
pdf_generation_status = {
    'generating': False,
    'progress': 0,
    'message': '',
    'filename': None
}


def emit_system_data(data):
    """실시간 시스템 데이터 전송"""
    socketio.emit('system_data', data)


@app.route('/')
def index():
    """메인 대시보드 페이지"""
    return render_template('index.html')


@app.route('/api/status')
def get_status():
    """현재 시스템 상태 반환"""
    return jsonify(collector.collect_once())


@app.route('/api/history')
def get_history():
    """히스토리 데이터 반환"""
    return jsonify(collector.get_history())


@app.route('/api/statistics')
def get_statistics():
    """통계 데이터 반환"""
    return jsonify(collector.get_statistics())


@app.route('/api/generate-pdf', methods=['POST'])
def generate_pdf():
    """PDF 보고서 생성 시작"""
    global pdf_generation_status

    with pdf_status_lock:
        if pdf_generation_status['generating']:
            logger.warning("PDF 생성 요청 거부: 이미 생성 진행 중")
            return jsonify({
                'success': False,
                'message': 'PDF 생성이 이미 진행 중입니다.'
            })

        # 백그라운드에서 PDF 생성
        thread = threading.Thread(target=_generate_pdf_background)
        thread.daemon = True
        thread.start()

        logger.info("PDF 생성 백그라운드 작업 시작")

    return jsonify({
        'success': True,
        'message': '5분간 데이터 수집을 시작합니다...'
    })


def _generate_pdf_background():
    """백그라운드에서 PDF 생성"""
    global pdf_generation_status

    with pdf_status_lock:
        pdf_generation_status = {
            'generating': True,
            'progress': 0,
            'message': '데이터 수집 시작...',
            'filename': None
        }
    socketio.emit('pdf_status', pdf_generation_status)

    try:
        # 기존 히스토리 비우고 새로 수집
        collector.clear_history()
        logger.info("PDF 생성을 위한 데이터 수집 시작")

        # 5분(300초) 동안 데이터 수집
        duration = config.PDF_REPORT_DURATION
        start_time = time.time()

        while time.time() - start_time < duration:
            elapsed = time.time() - start_time
            progress = int((elapsed / duration) * 100)
            remaining = int(duration - elapsed)

            with pdf_status_lock:
                pdf_generation_status['progress'] = progress
                pdf_generation_status['message'] = f'데이터 수집 중... {remaining}초 남음'
            socketio.emit('pdf_status', pdf_generation_status)

            time.sleep(1)

        # PDF 생성
        logger.info("데이터 수집 완료, PDF 생성 시작")
        with pdf_status_lock:
            pdf_generation_status['message'] = 'PDF 보고서 생성 중...'
            pdf_generation_status['progress'] = 95
        socketio.emit('pdf_status', pdf_generation_status)

        history = collector.get_history()
        statistics = collector.get_statistics()

        filepath = pdf_generator.generate_report(history, statistics)
        filename = os.path.basename(filepath)

        logger.info(f"PDF 생성 완료: {filename}")
        with pdf_status_lock:
            pdf_generation_status['generating'] = False
            pdf_generation_status['progress'] = 100
            pdf_generation_status['message'] = 'PDF 생성 완료!'
            pdf_generation_status['filename'] = filename
        socketio.emit('pdf_status', pdf_generation_status)

    except Exception as e:
        logger.exception(f"PDF 생성 중 오류 발생: {e}")
        with pdf_status_lock:
            pdf_generation_status['generating'] = False
            pdf_generation_status['progress'] = 0
            pdf_generation_status['message'] = f'오류 발생: {str(e)}'
        socketio.emit('pdf_status', pdf_generation_status)


@app.route('/api/pdf-status')
def get_pdf_status():
    """PDF 생성 상태 반환"""
    return jsonify(pdf_generation_status)


@app.route('/api/download-pdf/<filename>')
def download_pdf(filename):
    """PDF 파일 다운로드 (보안 검증 포함)"""
    # 파일명 보안 검증
    filename = secure_filename(filename)

    # PDF 파일만 허용
    if not filename.endswith('.pdf'):
        logger.warning(f"잘못된 파일 다운로드 시도: {filename}")
        return jsonify({'error': 'Invalid file type'}), 400

    # 경로 순회 공격 방지
    filepath = os.path.join(config.PDF_OUTPUT_DIR, filename)
    filepath = os.path.abspath(filepath)

    # PDF_OUTPUT_DIR 내부 파일인지 확인
    if not filepath.startswith(os.path.abspath(config.PDF_OUTPUT_DIR)):
        logger.warning(f"경로 순회 시도 감지: {filename}")
        return jsonify({'error': 'Invalid file path'}), 400

    if os.path.exists(filepath):
        logger.info(f"PDF 다운로드: {filename}")
        return send_file(filepath, as_attachment=True, download_name=filename)

    logger.warning(f"존재하지 않는 파일 요청: {filename}")
    return jsonify({'error': 'File not found'}), 404


@app.route('/api/pdf-list')
def list_pdfs():
    """생성된 PDF 목록 반환"""
    pdfs = []
    try:
        if os.path.exists(config.PDF_OUTPUT_DIR):
            for f in os.listdir(config.PDF_OUTPUT_DIR):
                if f.endswith('.pdf'):
                    filepath = os.path.join(config.PDF_OUTPUT_DIR, f)
                    pdfs.append({
                        'filename': f,
                        'created': datetime.fromtimestamp(os.path.getctime(filepath)).isoformat(),
                        'size_kb': round(os.path.getsize(filepath) / 1024, 2)
                    })
        return jsonify(sorted(pdfs, key=lambda x: x['created'], reverse=True))
    except Exception as e:
        logger.exception(f"PDF 목록 조회 중 오류: {e}")
        return jsonify({'error': 'Failed to list PDFs'}), 500


@socketio.on('connect')
def handle_connect():
    """클라이언트 연결 시"""
    logger.info("클라이언트 연결됨")
    emit('connected', {'message': '서버에 연결되었습니다.'})


@socketio.on('disconnect')
def handle_disconnect():
    """클라이언트 연결 해제 시"""
    logger.info("클라이언트 연결 해제됨")


def start_background_collector():
    """백그라운드 데이터 수집 시작"""
    collector.start_collecting(
        interval=config.MONITOR_INTERVAL,
        callback=emit_system_data
    )


if __name__ == '__main__':
    logger.info("=" * 50)
    logger.info("시스템 리소스 실시간 모니터링 시스템")
    logger.info("=" * 50)
    logger.info(f"서버 주소: http://{config.HOST}:{config.PORT}")
    logger.info(f"모니터링 주기: {config.MONITOR_INTERVAL}초")
    logger.info(f"히스토리 보관: {config.HISTORY_DURATION}초")
    logger.info(f"DEBUG 모드: {config.DEBUG}")
    logger.info(f"CORS 허용 도메인: {config.CORS_ALLOWED_ORIGINS}")
    logger.info("=" * 50)

    # 백그라운드 데이터 수집 시작
    start_background_collector()

    # 서버 실행
    socketio.run(
        app,
        host=config.HOST,
        port=config.PORT,
        debug=config.DEBUG,
        use_reloader=False,
        allow_unsafe_werkzeug=config.DEBUG  # DEBUG 모드일 때만 허용
    )
