"""
시스템 리소스 통합 수집기
"""
import time
import threading
import logging
from collections import deque
from datetime import datetime

from .cpu_monitor import CPUMonitor
from .gpu_monitor import GPUMonitor
from .memory_monitor import MemoryMonitor
from .disk_monitor import DiskMonitor
from .network_monitor import NetworkMonitor

logger = logging.getLogger(__name__)

class SystemCollector:
    """시스템 리소스 통합 수집 클래스"""
    
    def __init__(self, history_duration=300):
        """
        Args:
            history_duration: 히스토리 보관 시간 (초)
        """
        self.cpu_monitor = CPUMonitor()
        self.gpu_monitor = GPUMonitor()
        self.memory_monitor = MemoryMonitor()
        self.disk_monitor = DiskMonitor()
        self.network_monitor = NetworkMonitor()
        
        # 히스토리 데이터 저장 (초당 1개 데이터)
        self.history_duration = history_duration
        self.history = deque(maxlen=history_duration)
        
        # 수집 스레드 관련
        self.collecting = False
        self.collect_thread = None
        self.lock = threading.Lock()
    
    def collect_once(self) -> dict:
        """한 번의 데이터 수집 수행"""
        timestamp = datetime.now().isoformat()
        
        data = {
            'timestamp': timestamp,
            'cpu': self.cpu_monitor.get_stats(),
            'gpu': self.gpu_monitor.get_stats(),
            'memory': self.memory_monitor.get_stats(),
            'disk': self.disk_monitor.get_stats(),
            'network': self.network_monitor.get_stats()
        }
        
        return data
    
    def start_collecting(self, interval=1, callback=None):
        """
        백그라운드 데이터 수집 시작
        
        Args:
            interval: 수집 간격 (초)
            callback: 데이터 수집 시 호출할 콜백 함수
        """
        if self.collecting:
            return
        
        self.collecting = True
        self.collect_thread = threading.Thread(
            target=self._collect_loop,
            args=(interval, callback),
            daemon=True
        )
        self.collect_thread.start()
    
    def stop_collecting(self):
        """백그라운드 데이터 수집 중지"""
        self.collecting = False
        if self.collect_thread:
            self.collect_thread.join(timeout=2)
    
    def _collect_loop(self, interval, callback):
        """데이터 수집 루프"""
        while self.collecting:
            try:
                data = self.collect_once()

                with self.lock:
                    self.history.append(data)

                if callback:
                    callback(data)

            except KeyboardInterrupt:
                logger.info("데이터 수집 중단 (Ctrl+C)")
                break
            except Exception as e:
                logger.exception(f"데이터 수집 오류: {e}")
                # 오류 발생 시에도 계속 수집 시도

            time.sleep(interval)
    
    def get_history(self, duration=None) -> list:
        """
        히스토리 데이터 반환
        
        Args:
            duration: 반환할 기간 (초). None이면 전체 반환
        """
        with self.lock:
            if duration is None:
                return list(self.history)
            else:
                return list(self.history)[-duration:]
    
    def get_statistics(self, duration=None) -> dict:
        """
        통계 데이터 계산
        
        Args:
            duration: 통계 계산 기간 (초)
        """
        history = self.get_history(duration)
        
        if not history:
            return {}
        
        # CPU 통계
        cpu_percents = [d['cpu']['usage']['percent'] for d in history]
        
        # GPU 통계
        gpu_utilizations = []
        gpu_temps = []
        for d in history:
            if d['gpu']['available'] and d['gpu']['gpus']:
                gpu_utilizations.append(d['gpu']['gpus'][0]['utilization'])
                if d['gpu']['gpus'][0]['temperature']:
                    gpu_temps.append(d['gpu']['gpus'][0]['temperature'])
        
        # 메모리 통계
        memory_percents = [d['memory']['virtual']['percent'] for d in history]
        
        # 네트워크 통계
        download_speeds = [d['network']['io_speed']['download_speed_kb'] for d in history]
        upload_speeds = [d['network']['io_speed']['upload_speed_kb'] for d in history]
        
        return {
            'duration_seconds': len(history),
            'sample_count': len(history),
            'start_time': history[0]['timestamp'],
            'end_time': history[-1]['timestamp'],
            'cpu': {
                'avg': round(sum(cpu_percents) / len(cpu_percents), 2),
                'max': round(max(cpu_percents), 2),
                'min': round(min(cpu_percents), 2)
            },
            'gpu': {
                'available': len(gpu_utilizations) > 0,
                'avg': round(sum(gpu_utilizations) / len(gpu_utilizations), 2) if gpu_utilizations else None,
                'max': round(max(gpu_utilizations), 2) if gpu_utilizations else None,
                'min': round(min(gpu_utilizations), 2) if gpu_utilizations else None,
                'temp_avg': round(sum(gpu_temps) / len(gpu_temps), 1) if gpu_temps else None,
                'temp_max': round(max(gpu_temps), 1) if gpu_temps else None
            },
            'memory': {
                'avg': round(sum(memory_percents) / len(memory_percents), 2),
                'max': round(max(memory_percents), 2),
                'min': round(min(memory_percents), 2)
            },
            'network': {
                'download_avg_kb': round(sum(download_speeds) / len(download_speeds), 2),
                'download_max_kb': round(max(download_speeds), 2),
                'upload_avg_kb': round(sum(upload_speeds) / len(upload_speeds), 2),
                'upload_max_kb': round(max(upload_speeds), 2)
            }
        }
    
    def clear_history(self):
        """히스토리 데이터 초기화"""
        with self.lock:
            self.history.clear()
    
    def cleanup(self):
        """리소스 정리"""
        self.stop_collecting()
        self.gpu_monitor.cleanup()
