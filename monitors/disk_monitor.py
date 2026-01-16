"""
디스크 모니터링 모듈
"""
import psutil
import time

class DiskMonitor:
    """디스크 리소스 모니터링 클래스"""
    
    def __init__(self):
        self.last_io = None
        self.last_io_time = None
    
    def get_partitions(self) -> list:
        """디스크 파티션 정보 반환"""
        partitions = []
        
        for partition in psutil.disk_partitions(all=False):
            try:
                usage = psutil.disk_usage(partition.mountpoint)
                partitions.append({
                    'device': partition.device,
                    'mountpoint': partition.mountpoint,
                    'fstype': partition.fstype,
                    'total_gb': round(usage.total / (1024**3), 2),
                    'used_gb': round(usage.used / (1024**3), 2),
                    'free_gb': round(usage.free / (1024**3), 2),
                    'percent': usage.percent
                })
            except (PermissionError, OSError):
                # 접근 불가 파티션 건너뛰기
                continue
        
        return partitions
    
    def get_io_counters(self) -> dict:
        """디스크 I/O 카운터 반환"""
        io = psutil.disk_io_counters()
        if io:
            return {
                'read_bytes': io.read_bytes,
                'write_bytes': io.write_bytes,
                'read_count': io.read_count,
                'write_count': io.write_count,
                'read_time_ms': io.read_time,
                'write_time_ms': io.write_time
            }
        return {}
    
    def get_io_speed(self) -> dict:
        """디스크 I/O 속도 계산 (bytes/sec)"""
        current_io = psutil.disk_io_counters()
        current_time = time.time()
        
        if self.last_io is None or self.last_io_time is None:
            self.last_io = current_io
            self.last_io_time = current_time
            return {
                'read_speed_mb': 0,
                'write_speed_mb': 0
            }
        
        time_delta = current_time - self.last_io_time
        if time_delta == 0:
            time_delta = 1
        
        read_speed = (current_io.read_bytes - self.last_io.read_bytes) / time_delta
        write_speed = (current_io.write_bytes - self.last_io.write_bytes) / time_delta
        
        self.last_io = current_io
        self.last_io_time = current_time
        
        return {
            'read_speed_mb': round(read_speed / (1024**2), 2),
            'write_speed_mb': round(write_speed / (1024**2), 2)
        }
    
    def get_stats(self) -> dict:
        """디스크 전체 통계 반환"""
        return {
            'partitions': self.get_partitions(),
            'io_counters': self.get_io_counters(),
            'io_speed': self.get_io_speed()
        }
