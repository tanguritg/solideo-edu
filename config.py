"""
시스템 리소스 모니터링 설정
"""
import os

# 서버 설정
HOST = '0.0.0.0'
PORT = 5000
DEBUG = True

# 모니터링 설정
MONITOR_INTERVAL = 1  # 데이터 수집 간격 (초)
HISTORY_DURATION = 300  # 히스토리 보관 시간 (초) - 5분
CHART_DATA_POINTS = 60  # 차트에 표시할 데이터 포인트 수

# PDF 보고서 설정
PDF_OUTPUT_DIR = os.path.join(os.path.dirname(__file__), 'output')
PDF_REPORT_DURATION = 300  # PDF 보고서 데이터 수집 시간 (초) - 5분

# 디렉토리 생성
os.makedirs(PDF_OUTPUT_DIR, exist_ok=True)
