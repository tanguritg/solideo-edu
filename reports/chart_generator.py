"""
차트 이미지 생성 모듈
"""
import io
import matplotlib
matplotlib.use('Agg')  # GUI 없이 사용
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from datetime import datetime

# 한글 폰트 설정
plt.rcParams['font.family'] = 'Malgun Gothic'
plt.rcParams['axes.unicode_minus'] = False

class ChartGenerator:
    """Matplotlib을 사용한 차트 이미지 생성 클래스"""
    
    def __init__(self):
        self.figure_size = (10, 4)
        self.dpi = 100
        self.style = 'dark_background'
    
    def _parse_timestamps(self, history: list) -> list:
        """타임스탬프 파싱"""
        timestamps = []
        for d in history:
            try:
                ts = datetime.fromisoformat(d['timestamp'])
                timestamps.append(ts)
            except Exception:
                timestamps.append(datetime.now())
        return timestamps
    
    def create_cpu_chart(self, history: list) -> bytes:
        """CPU 사용률 차트 생성"""
        with plt.style.context(self.style):
            fig, ax = plt.subplots(figsize=self.figure_size, dpi=self.dpi)
            
            timestamps = self._parse_timestamps(history)
            cpu_values = [d['cpu']['usage']['percent'] for d in history]
            
            ax.fill_between(timestamps, cpu_values, alpha=0.3, color='#00d4ff')
            ax.plot(timestamps, cpu_values, color='#00d4ff', linewidth=2)
            
            ax.set_xlabel('시간', fontsize=10)
            ax.set_ylabel('CPU 사용률 (%)', fontsize=10)
            ax.set_title('CPU 사용률 추이', fontsize=14, fontweight='bold')
            ax.set_ylim(0, 100)
            ax.grid(True, alpha=0.3)
            
            ax.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))
            plt.xticks(rotation=45)
            
            plt.tight_layout()
            
            buf = io.BytesIO()
            plt.savefig(buf, format='png', facecolor=fig.get_facecolor())
            plt.close(fig)
            buf.seek(0)
            
            return buf.getvalue()
    
    def create_memory_chart(self, history: list) -> bytes:
        """메모리 사용률 차트 생성"""
        with plt.style.context(self.style):
            fig, ax = plt.subplots(figsize=self.figure_size, dpi=self.dpi)
            
            timestamps = self._parse_timestamps(history)
            memory_values = [d['memory']['virtual']['percent'] for d in history]
            
            ax.fill_between(timestamps, memory_values, alpha=0.3, color='#ff6b6b')
            ax.plot(timestamps, memory_values, color='#ff6b6b', linewidth=2)
            
            ax.set_xlabel('시간', fontsize=10)
            ax.set_ylabel('메모리 사용률 (%)', fontsize=10)
            ax.set_title('메모리 사용률 추이', fontsize=14, fontweight='bold')
            ax.set_ylim(0, 100)
            ax.grid(True, alpha=0.3)
            
            ax.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))
            plt.xticks(rotation=45)
            
            plt.tight_layout()
            
            buf = io.BytesIO()
            plt.savefig(buf, format='png', facecolor=fig.get_facecolor())
            plt.close(fig)
            buf.seek(0)
            
            return buf.getvalue()
    
    def create_gpu_chart(self, history: list) -> bytes:
        """GPU 사용률 및 온도 차트 생성"""
        with plt.style.context(self.style):
            fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(self.figure_size[0], 6), dpi=self.dpi)
            
            timestamps = self._parse_timestamps(history)
            
            # GPU 사용률
            gpu_utils = []
            gpu_temps = []
            for d in history:
                if d['gpu']['available'] and d['gpu']['gpus']:
                    gpu_utils.append(d['gpu']['gpus'][0]['utilization'])
                    gpu_temps.append(d['gpu']['gpus'][0]['temperature'] or 0)
                else:
                    gpu_utils.append(0)
                    gpu_temps.append(0)
            
            ax1.fill_between(timestamps, gpu_utils, alpha=0.3, color='#4ecdc4')
            ax1.plot(timestamps, gpu_utils, color='#4ecdc4', linewidth=2)
            ax1.set_ylabel('GPU 사용률 (%)', fontsize=10)
            ax1.set_title('GPU 사용률 추이', fontsize=14, fontweight='bold')
            ax1.set_ylim(0, 100)
            ax1.grid(True, alpha=0.3)
            ax1.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))
            
            # GPU 온도
            ax2.fill_between(timestamps, gpu_temps, alpha=0.3, color='#ffd93d')
            ax2.plot(timestamps, gpu_temps, color='#ffd93d', linewidth=2)
            ax2.set_xlabel('시간', fontsize=10)
            ax2.set_ylabel('GPU 온도 (°C)', fontsize=10)
            ax2.set_title('GPU 온도 추이', fontsize=14, fontweight='bold')
            ax2.grid(True, alpha=0.3)
            ax2.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))
            plt.xticks(rotation=45)
            
            plt.tight_layout()
            
            buf = io.BytesIO()
            plt.savefig(buf, format='png', facecolor=fig.get_facecolor())
            plt.close(fig)
            buf.seek(0)
            
            return buf.getvalue()
    
    def create_network_chart(self, history: list) -> bytes:
        """네트워크 트래픽 차트 생성"""
        with plt.style.context(self.style):
            fig, ax = plt.subplots(figsize=self.figure_size, dpi=self.dpi)
            
            timestamps = self._parse_timestamps(history)
            download_speeds = [d['network']['io_speed']['download_speed_kb'] for d in history]
            upload_speeds = [d['network']['io_speed']['upload_speed_kb'] for d in history]
            
            ax.fill_between(timestamps, download_speeds, alpha=0.3, color='#6c5ce7')
            ax.plot(timestamps, download_speeds, color='#6c5ce7', linewidth=2, label='다운로드')
            
            ax.fill_between(timestamps, upload_speeds, alpha=0.3, color='#fd79a8')
            ax.plot(timestamps, upload_speeds, color='#fd79a8', linewidth=2, label='업로드')
            
            ax.set_xlabel('시간', fontsize=10)
            ax.set_ylabel('속도 (KB/s)', fontsize=10)
            ax.set_title('네트워크 트래픽 추이', fontsize=14, fontweight='bold')
            ax.legend(loc='upper right')
            ax.grid(True, alpha=0.3)
            
            ax.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))
            plt.xticks(rotation=45)
            
            plt.tight_layout()
            
            buf = io.BytesIO()
            plt.savefig(buf, format='png', facecolor=fig.get_facecolor())
            plt.close(fig)
            buf.seek(0)
            
            return buf.getvalue()
    
    def create_disk_io_chart(self, history: list) -> bytes:
        """디스크 I/O 차트 생성"""
        with plt.style.context(self.style):
            fig, ax = plt.subplots(figsize=self.figure_size, dpi=self.dpi)
            
            timestamps = self._parse_timestamps(history)
            read_speeds = [d['disk']['io_speed']['read_speed_mb'] for d in history]
            write_speeds = [d['disk']['io_speed']['write_speed_mb'] for d in history]
            
            ax.fill_between(timestamps, read_speeds, alpha=0.3, color='#00b894')
            ax.plot(timestamps, read_speeds, color='#00b894', linewidth=2, label='읽기')
            
            ax.fill_between(timestamps, write_speeds, alpha=0.3, color='#e17055')
            ax.plot(timestamps, write_speeds, color='#e17055', linewidth=2, label='쓰기')
            
            ax.set_xlabel('시간', fontsize=10)
            ax.set_ylabel('속도 (MB/s)', fontsize=10)
            ax.set_title('디스크 I/O 추이', fontsize=14, fontweight='bold')
            ax.legend(loc='upper right')
            ax.grid(True, alpha=0.3)
            
            ax.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))
            plt.xticks(rotation=45)
            
            plt.tight_layout()
            
            buf = io.BytesIO()
            plt.savefig(buf, format='png', facecolor=fig.get_facecolor())
            plt.close(fig)
            buf.seek(0)
            
            return buf.getvalue()
    
    def create_combined_overview(self, history: list) -> bytes:
        """통합 개요 차트 생성"""
        with plt.style.context(self.style):
            fig, axes = plt.subplots(2, 2, figsize=(12, 8), dpi=self.dpi)
            
            timestamps = self._parse_timestamps(history)
            
            # CPU
            cpu_values = [d['cpu']['usage']['percent'] for d in history]
            axes[0, 0].fill_between(timestamps, cpu_values, alpha=0.3, color='#00d4ff')
            axes[0, 0].plot(timestamps, cpu_values, color='#00d4ff', linewidth=2)
            axes[0, 0].set_title('CPU 사용률 (%)', fontsize=12, fontweight='bold')
            axes[0, 0].set_ylim(0, 100)
            axes[0, 0].grid(True, alpha=0.3)
            
            # Memory
            memory_values = [d['memory']['virtual']['percent'] for d in history]
            axes[0, 1].fill_between(timestamps, memory_values, alpha=0.3, color='#ff6b6b')
            axes[0, 1].plot(timestamps, memory_values, color='#ff6b6b', linewidth=2)
            axes[0, 1].set_title('메모리 사용률 (%)', fontsize=12, fontweight='bold')
            axes[0, 1].set_ylim(0, 100)
            axes[0, 1].grid(True, alpha=0.3)
            
            # GPU
            gpu_utils = []
            for d in history:
                if d['gpu']['available'] and d['gpu']['gpus']:
                    gpu_utils.append(d['gpu']['gpus'][0]['utilization'])
                else:
                    gpu_utils.append(0)
            axes[1, 0].fill_between(timestamps, gpu_utils, alpha=0.3, color='#4ecdc4')
            axes[1, 0].plot(timestamps, gpu_utils, color='#4ecdc4', linewidth=2)
            axes[1, 0].set_title('GPU 사용률 (%)', fontsize=12, fontweight='bold')
            axes[1, 0].set_ylim(0, 100)
            axes[1, 0].grid(True, alpha=0.3)
            
            # Network
            download_speeds = [d['network']['io_speed']['download_speed_kb'] for d in history]
            axes[1, 1].fill_between(timestamps, download_speeds, alpha=0.3, color='#6c5ce7')
            axes[1, 1].plot(timestamps, download_speeds, color='#6c5ce7', linewidth=2)
            axes[1, 1].set_title('네트워크 다운로드 (KB/s)', fontsize=12, fontweight='bold')
            axes[1, 1].grid(True, alpha=0.3)
            
            for ax in axes.flat:
                ax.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M'))
                for label in ax.get_xticklabels():
                    label.set_rotation(45)
            
            plt.tight_layout()
            
            buf = io.BytesIO()
            plt.savefig(buf, format='png', facecolor=fig.get_facecolor())
            plt.close(fig)
            buf.seek(0)
            
            return buf.getvalue()
