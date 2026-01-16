"""
PDF 보고서 생성 모듈
"""
import io
import os
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch, cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle, PageBreak
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from .chart_generator import ChartGenerator

class PDFReportGenerator:
    """시스템 리소스 모니터링 PDF 보고서 생성 클래스"""
    
    def __init__(self, output_dir: str):
        self.output_dir = output_dir
        self.chart_generator = ChartGenerator()
        self._register_fonts()
        self.styles = self._create_styles()
    
    def _register_fonts(self):
        """한글 폰트 등록 (플랫폼별 처리)"""
        import platform
        import logging

        logger = logging.getLogger(__name__)
        system = platform.system()

        try:
            if system == 'Windows':
                # Windows 맑은 고딕 폰트
                font_path = "C:/Windows/Fonts/malgun.ttf"
                bold_font_path = "C:/Windows/Fonts/malgunbd.ttf"

                if os.path.exists(font_path):
                    pdfmetrics.registerFont(TTFont('MalgunGothic', font_path))
                    if os.path.exists(bold_font_path):
                        pdfmetrics.registerFont(TTFont('MalgunGothicBold', bold_font_path))
                    logger.info("Windows 한글 폰트 등록 성공")
                else:
                    logger.warning("맑은 고딕 폰트를 찾을 수 없습니다")

            elif system == 'Darwin':  # macOS
                # macOS AppleGothic 또는 NanumGothic
                font_paths = [
                    '/Library/Fonts/AppleGothic.ttf',
                    '/System/Library/Fonts/AppleSDGothicNeo.ttc',
                    '/Library/Fonts/NanumGothic.ttf'
                ]

                for font_path in font_paths:
                    if os.path.exists(font_path):
                        pdfmetrics.registerFont(TTFont('MalgunGothic', font_path))
                        pdfmetrics.registerFont(TTFont('MalgunGothicBold', font_path))
                        logger.info(f"macOS 한글 폰트 등록 성공: {font_path}")
                        break
                else:
                    logger.warning("macOS 한글 폰트를 찾을 수 없습니다")

            elif system == 'Linux':
                # Linux Nanum 폰트
                font_paths = [
                    '/usr/share/fonts/truetype/nanum/NanumGothic.ttf',
                    '/usr/share/fonts/truetype/nanum/NanumBarunGothic.ttf',
                    '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
                ]

                for font_path in font_paths:
                    if os.path.exists(font_path):
                        pdfmetrics.registerFont(TTFont('MalgunGothic', font_path))
                        pdfmetrics.registerFont(TTFont('MalgunGothicBold', font_path))
                        logger.info(f"Linux 한글 폰트 등록 성공: {font_path}")
                        break
                else:
                    logger.warning("Linux 한글 폰트를 찾을 수 없습니다. 기본 폰트를 사용합니다.")

        except Exception as e:
            logger.warning(f"폰트 등록 실패 (기본 폰트 사용): {e}")
    
    def _create_styles(self) -> dict:
        """스타일 생성"""
        styles = getSampleStyleSheet()
        
        try:
            font_name = 'MalgunGothic'
            styles.add(ParagraphStyle(
                name='KoreanTitle',
                fontName=font_name,
                fontSize=24,
                leading=30,
                alignment=1,
                spaceAfter=20
            ))
            styles.add(ParagraphStyle(
                name='KoreanHeading',
                fontName=font_name,
                fontSize=16,
                leading=20,
                spaceAfter=12,
                spaceBefore=12
            ))
            styles.add(ParagraphStyle(
                name='KoreanBody',
                fontName=font_name,
                fontSize=10,
                leading=14
            ))
            styles.add(ParagraphStyle(
                name='KoreanSmall',
                fontName=font_name,
                fontSize=8,
                leading=10,
                textColor=colors.gray
            ))
        except Exception:
            # 폰트가 없으면 기본 스타일 사용
            styles.add(ParagraphStyle(
                name='KoreanTitle',
                fontSize=24,
                leading=30,
                alignment=1,
                spaceAfter=20
            ))
            styles.add(ParagraphStyle(
                name='KoreanHeading',
                fontSize=16,
                leading=20,
                spaceAfter=12,
                spaceBefore=12
            ))
            styles.add(ParagraphStyle(
                name='KoreanBody',
                fontSize=10,
                leading=14
            ))
            styles.add(ParagraphStyle(
                name='KoreanSmall',
                fontSize=8,
                leading=10,
                textColor=colors.gray
            ))
        
        return styles
    
    def generate_report(self, history: list, statistics: dict, filename: str = None) -> str:
        """
        PDF 보고서 생성
        
        Args:
            history: 히스토리 데이터 리스트
            statistics: 통계 데이터
            filename: 출력 파일명 (None이면 자동 생성)
        
        Returns:
            생성된 PDF 파일 경로
        """
        if filename is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f'system_report_{timestamp}.pdf'
        
        filepath = os.path.join(self.output_dir, filename)
        
        doc = SimpleDocTemplate(
            filepath,
            pagesize=A4,
            rightMargin=1.5*cm,
            leftMargin=1.5*cm,
            topMargin=2*cm,
            bottomMargin=2*cm
        )
        
        elements = []
        
        # 표지
        elements.extend(self._create_cover(statistics))
        elements.append(PageBreak())
        
        # 요약 통계
        elements.extend(self._create_summary_section(statistics))
        elements.append(Spacer(1, 20))
        
        # 통합 개요 차트
        elements.extend(self._create_overview_chart(history))
        elements.append(PageBreak())
        
        # CPU 섹션
        elements.extend(self._create_cpu_section(history, statistics))
        elements.append(Spacer(1, 20))
        
        # 메모리 섹션
        elements.extend(self._create_memory_section(history, statistics))
        elements.append(PageBreak())
        
        # GPU 섹션
        if statistics.get('gpu', {}).get('available'):
            elements.extend(self._create_gpu_section(history, statistics))
            elements.append(Spacer(1, 20))
        
        # 네트워크 섹션
        elements.extend(self._create_network_section(history, statistics))
        elements.append(PageBreak())
        
        # 디스크 섹션
        elements.extend(self._create_disk_section(history))
        
        # PDF 빌드
        doc.build(elements)
        
        return filepath
    
    def _create_cover(self, statistics: dict) -> list:
        """표지 생성"""
        elements = []
        
        elements.append(Spacer(1, 3*inch))
        elements.append(Paragraph(
            "시스템 리소스 모니터링 보고서",
            self.styles['KoreanTitle']
        ))
        elements.append(Spacer(1, 0.5*inch))
        elements.append(Paragraph(
            "System Resource Monitoring Report",
            self.styles['KoreanBody']
        ))
        elements.append(Spacer(1, 1*inch))
        
        # 보고서 정보
        info_data = [
            ['생성 시간', datetime.now().strftime('%Y-%m-%d %H:%M:%S')],
            ['모니터링 기간', f"{statistics.get('duration_seconds', 0)} 초"],
            ['샘플 수', f"{statistics.get('sample_count', 0)} 개"],
            ['시작 시간', statistics.get('start_time', 'N/A')[:19] if statistics.get('start_time') else 'N/A'],
            ['종료 시간', statistics.get('end_time', 'N/A')[:19] if statistics.get('end_time') else 'N/A'],
        ]
        
        info_table = Table(info_data, colWidths=[3*cm, 8*cm])
        info_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), 'MalgunGothic'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
            ('ALIGN', (1, 0), (1, -1), 'LEFT'),
            ('TEXTCOLOR', (0, 0), (0, -1), colors.gray),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ]))
        elements.append(info_table)
        
        return elements
    
    def _create_summary_section(self, statistics: dict) -> list:
        """요약 통계 섹션 생성"""
        elements = []
        
        elements.append(Paragraph("📊 요약 통계", self.styles['KoreanHeading']))
        
        # 통계 테이블
        cpu_stats = statistics.get('cpu', {})
        memory_stats = statistics.get('memory', {})
        gpu_stats = statistics.get('gpu', {})
        network_stats = statistics.get('network', {})
        
        table_data = [
            ['리소스', '평균', '최대', '최소'],
            ['CPU 사용률 (%)', 
             f"{cpu_stats.get('avg', 'N/A')}", 
             f"{cpu_stats.get('max', 'N/A')}", 
             f"{cpu_stats.get('min', 'N/A')}"],
            ['메모리 사용률 (%)', 
             f"{memory_stats.get('avg', 'N/A')}", 
             f"{memory_stats.get('max', 'N/A')}", 
             f"{memory_stats.get('min', 'N/A')}"],
        ]
        
        if gpu_stats.get('available'):
            table_data.append([
                'GPU 사용률 (%)', 
                f"{gpu_stats.get('avg', 'N/A')}", 
                f"{gpu_stats.get('max', 'N/A')}", 
                f"{gpu_stats.get('min', 'N/A')}"
            ])
            if gpu_stats.get('temp_avg'):
                table_data.append([
                    'GPU 온도 (°C)', 
                    f"{gpu_stats.get('temp_avg', 'N/A')}", 
                    f"{gpu_stats.get('temp_max', 'N/A')}", 
                    '-'
                ])
        
        table_data.append([
            '다운로드 속도 (KB/s)', 
            f"{network_stats.get('download_avg_kb', 'N/A')}", 
            f"{network_stats.get('download_max_kb', 'N/A')}", 
            '-'
        ])
        table_data.append([
            '업로드 속도 (KB/s)', 
            f"{network_stats.get('upload_avg_kb', 'N/A')}", 
            f"{network_stats.get('upload_max_kb', 'N/A')}", 
            '-'
        ])
        
        table = Table(table_data, colWidths=[5*cm, 3*cm, 3*cm, 3*cm])
        table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), 'MalgunGothic'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2c3e50')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'MalgunGothicBold'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
            ('TOPPADDING', (0, 0), (-1, -1), 10),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.gray),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#ecf0f1'), colors.white]),
        ]))
        elements.append(table)
        
        return elements
    
    def _create_overview_chart(self, history: list) -> list:
        """통합 개요 차트 섹션 생성"""
        elements = []
        
        elements.append(Paragraph("📈 리소스 사용 추이 개요", self.styles['KoreanHeading']))
        
        chart_bytes = self.chart_generator.create_combined_overview(history)
        chart_image = Image(io.BytesIO(chart_bytes), width=16*cm, height=10*cm)
        elements.append(chart_image)
        
        return elements
    
    def _create_cpu_section(self, history: list, statistics: dict) -> list:
        """CPU 섹션 생성"""
        elements = []
        
        elements.append(Paragraph("🖥️ CPU 사용률", self.styles['KoreanHeading']))
        
        chart_bytes = self.chart_generator.create_cpu_chart(history)
        chart_image = Image(io.BytesIO(chart_bytes), width=16*cm, height=6*cm)
        elements.append(chart_image)
        
        return elements
    
    def _create_memory_section(self, history: list, statistics: dict) -> list:
        """메모리 섹션 생성"""
        elements = []
        
        elements.append(Paragraph("💾 메모리 사용률", self.styles['KoreanHeading']))
        
        chart_bytes = self.chart_generator.create_memory_chart(history)
        chart_image = Image(io.BytesIO(chart_bytes), width=16*cm, height=6*cm)
        elements.append(chart_image)
        
        return elements
    
    def _create_gpu_section(self, history: list, statistics: dict) -> list:
        """GPU 섹션 생성"""
        elements = []
        
        elements.append(Paragraph("🎮 GPU 사용률 및 온도", self.styles['KoreanHeading']))
        
        chart_bytes = self.chart_generator.create_gpu_chart(history)
        chart_image = Image(io.BytesIO(chart_bytes), width=16*cm, height=9*cm)
        elements.append(chart_image)
        
        return elements
    
    def _create_network_section(self, history: list, statistics: dict) -> list:
        """네트워크 섹션 생성"""
        elements = []
        
        elements.append(Paragraph("🌐 네트워크 트래픽", self.styles['KoreanHeading']))
        
        chart_bytes = self.chart_generator.create_network_chart(history)
        chart_image = Image(io.BytesIO(chart_bytes), width=16*cm, height=6*cm)
        elements.append(chart_image)
        
        return elements
    
    def _create_disk_section(self, history: list) -> list:
        """디스크 섹션 생성"""
        elements = []
        
        elements.append(Paragraph("💿 디스크 I/O", self.styles['KoreanHeading']))
        
        chart_bytes = self.chart_generator.create_disk_io_chart(history)
        chart_image = Image(io.BytesIO(chart_bytes), width=16*cm, height=6*cm)
        elements.append(chart_image)
        
        # 최신 디스크 정보 테이블
        if history:
            latest = history[-1]
            partitions = latest.get('disk', {}).get('partitions', [])
            
            if partitions:
                elements.append(Spacer(1, 15))
                elements.append(Paragraph("디스크 파티션 정보", self.styles['KoreanBody']))
                
                table_data = [['드라이브', '전체 (GB)', '사용 (GB)', '여유 (GB)', '사용률 (%)']]
                for p in partitions:
                    table_data.append([
                        p['mountpoint'],
                        f"{p['total_gb']:.1f}",
                        f"{p['used_gb']:.1f}",
                        f"{p['free_gb']:.1f}",
                        f"{p['percent']:.1f}"
                    ])
                
                table = Table(table_data, colWidths=[3*cm, 3*cm, 3*cm, 3*cm, 3*cm])
                table.setStyle(TableStyle([
                    ('FONTNAME', (0, 0), (-1, -1), 'MalgunGothic'),
                    ('FONTSIZE', (0, 0), (-1, -1), 9),
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2c3e50')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                    ('TOPPADDING', (0, 0), (-1, -1), 8),
                    ('GRID', (0, 0), (-1, -1), 0.5, colors.gray),
                ]))
                elements.append(table)
        
        return elements
