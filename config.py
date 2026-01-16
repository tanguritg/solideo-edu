"""
시스템 리소스 모니터링 설정
"""
import os
import secrets
from dotenv import load_dotenv

# .env 파일 로드
load_dotenv()

# 서버 설정
HOST = os.getenv('HOST', 'localhost')
PORT = int(os.getenv('PORT', 5000))
DEBUG = os.getenv('DEBUG', 'False').lower() in ('true', '1', 'yes')

# 보안 설정
SECRET_KEY = os.getenv('SECRET_KEY')
if not SECRET_KEY:
    # SECRET_KEY가 없으면 랜덤 생성 (개발 환경용)
    SECRET_KEY = secrets.token_hex(32)
    if DEBUG:
        print("⚠️  WARNING: SECRET_KEY가 설정되지 않아 임시 키를 사용합니다.")
        print("   프로덕션 환경에서는 반드시 .env 파일에 SECRET_KEY를 설정하세요!")

# CORS 설정
CORS_ALLOWED_ORIGINS_STR = os.getenv('CORS_ALLOWED_ORIGINS', 'http://localhost:5000')
if CORS_ALLOWED_ORIGINS_STR == '*':
    CORS_ALLOWED_ORIGINS = '*'
else:
    CORS_ALLOWED_ORIGINS = [origin.strip() for origin in CORS_ALLOWED_ORIGINS_STR.split(',')]

# 모니터링 설정
MONITOR_INTERVAL = int(os.getenv('MONITOR_INTERVAL', 1))  # 데이터 수집 간격 (초)
HISTORY_DURATION = int(os.getenv('HISTORY_DURATION', 300))  # 히스토리 보관 시간 (초) - 5분
CHART_DATA_POINTS = int(os.getenv('CHART_DATA_POINTS', 60))  # 차트에 표시할 데이터 포인트 수

# PDF 보고서 설정
PDF_OUTPUT_DIR = os.path.join(os.path.dirname(__file__), 'output')
PDF_REPORT_DURATION = int(os.getenv('PDF_REPORT_DURATION', 300))  # PDF 보고서 데이터 수집 시간 (초) - 5분

# 로깅 설정
LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
LOG_FILE = os.getenv('LOG_FILE', 'app.log')

# 디렉토리 생성
os.makedirs(PDF_OUTPUT_DIR, exist_ok=True)
