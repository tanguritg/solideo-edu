"""
시스템 리소스 실시간 모니터링 웹 애플리케이션
"""
import os
import threading
import time
from datetime import datetime
from flask import Flask, render_template, jsonify, send_file
from flask_socketio import SocketIO, emit

import config
from monitors import SystemCollector
from reports import PDFReportGenerator

# Flask 앱 초기화
app = Flask(__name__)
app.config['SECRET_KEY'] = 'system-monitor-secret-key'

# SocketIO 초기화
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

# 시스템 수집기 초기화
collector = SystemCollector(history_duration=config.HISTORY_DURATION)

# PDF 생성기 초기화
pdf_generator = PDFReportGenerator(config.PDF_OUTPUT_DIR)

# PDF 생성 상태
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
    
    if pdf_generation_status['generating']:
        return jsonify({
            'success': False,
            'message': 'PDF 생성이 이미 진행 중입니다.'
        })
    
    # 백그라운드에서 PDF 생성
    thread = threading.Thread(target=_generate_pdf_background)
    thread.daemon = True
    thread.start()
    
    return jsonify({
        'success': True,
        'message': '5분간 데이터 수집을 시작합니다...'
    })


def _generate_pdf_background():
    """백그라운드에서 PDF 생성"""
    global pdf_generation_status
    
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
        
        # 5분(300초) 동안 데이터 수집
        duration = config.PDF_REPORT_DURATION
        start_time = time.time()
        
        while time.time() - start_time < duration:
            elapsed = time.time() - start_time
            progress = int((elapsed / duration) * 100)
            remaining = int(duration - elapsed)
            
            pdf_generation_status['progress'] = progress
            pdf_generation_status['message'] = f'데이터 수집 중... {remaining}초 남음'
            socketio.emit('pdf_status', pdf_generation_status)
            
            time.sleep(1)
        
        # PDF 생성
        pdf_generation_status['message'] = 'PDF 보고서 생성 중...'
        pdf_generation_status['progress'] = 95
        socketio.emit('pdf_status', pdf_generation_status)
        
        history = collector.get_history()
        statistics = collector.get_statistics()
        
        filepath = pdf_generator.generate_report(history, statistics)
        filename = os.path.basename(filepath)
        
        pdf_generation_status['generating'] = False
        pdf_generation_status['progress'] = 100
        pdf_generation_status['message'] = 'PDF 생성 완료!'
        pdf_generation_status['filename'] = filename
        socketio.emit('pdf_status', pdf_generation_status)
        
    except Exception as e:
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
    """PDF 파일 다운로드"""
    filepath = os.path.join(config.PDF_OUTPUT_DIR, filename)
    if os.path.exists(filepath):
        return send_file(filepath, as_attachment=True, download_name=filename)
    return jsonify({'error': 'File not found'}), 404


@app.route('/api/pdf-list')
def list_pdfs():
    """생성된 PDF 목록 반환"""
    pdfs = []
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


@socketio.on('connect')
def handle_connect():
    """클라이언트 연결 시"""
    print(f"클라이언트 연결됨")
    emit('connected', {'message': '서버에 연결되었습니다.'})


@socketio.on('disconnect')
def handle_disconnect():
    """클라이언트 연결 해제 시"""
    print(f"클라이언트 연결 해제됨")


def start_background_collector():
    """백그라운드 데이터 수집 시작"""
    collector.start_collecting(
        interval=config.MONITOR_INTERVAL,
        callback=emit_system_data
    )


if __name__ == '__main__':
    print("=" * 50)
    print("시스템 리소스 실시간 모니터링 시스템")
    print("=" * 50)
    print(f"서버 주소: http://localhost:{config.PORT}")
    print(f"모니터링 주기: {config.MONITOR_INTERVAL}초")
    print(f"히스토리 보관: {config.HISTORY_DURATION}초")
    print("=" * 50)
    
    # 백그라운드 데이터 수집 시작
    start_background_collector()
    
    # 서버 실행
    socketio.run(
        app,
        host=config.HOST,
        port=config.PORT,
        debug=config.DEBUG,
        use_reloader=False,
        allow_unsafe_werkzeug=True
    )
