"""
네트워크 모니터링 모듈
"""
import psutil
import time

class NetworkMonitor:
    """네트워크 리소스 모니터링 클래스"""
    
    def __init__(self):
        self.last_io = None
        self.last_io_time = None
    
    def get_io_counters(self) -> dict:
        """네트워크 I/O 카운터 반환"""
        io = psutil.net_io_counters()
        return {
            'bytes_sent': io.bytes_sent,
            'bytes_recv': io.bytes_recv,
            'packets_sent': io.packets_sent,
            'packets_recv': io.packets_recv,
            'errin': io.errin,
            'errout': io.errout,
            'dropin': io.dropin,
            'dropout': io.dropout
        }
    
    def get_io_speed(self) -> dict:
        """네트워크 I/O 속도 계산 (bytes/sec)"""
        current_io = psutil.net_io_counters()
        current_time = time.time()
        
        if self.last_io is None or self.last_io_time is None:
            self.last_io = current_io
            self.last_io_time = current_time
            return {
                'upload_speed_mb': 0,
                'download_speed_mb': 0,
                'upload_speed_kb': 0,
                'download_speed_kb': 0
            }
        
        time_delta = current_time - self.last_io_time
        if time_delta == 0:
            time_delta = 1
        
        upload_speed = (current_io.bytes_sent - self.last_io.bytes_sent) / time_delta
        download_speed = (current_io.bytes_recv - self.last_io.bytes_recv) / time_delta
        
        self.last_io = current_io
        self.last_io_time = current_time
        
        return {
            'upload_speed_mb': round(upload_speed / (1024**2), 2),
            'download_speed_mb': round(download_speed / (1024**2), 2),
            'upload_speed_kb': round(upload_speed / 1024, 2),
            'download_speed_kb': round(download_speed / 1024, 2)
        }
    
    def get_interfaces(self) -> list:
        """네트워크 인터페이스 정보 반환"""
        interfaces = []
        
        addrs = psutil.net_if_addrs()
        stats = psutil.net_if_stats()
        io_counters = psutil.net_io_counters(pernic=True)
        
        for iface_name, addr_list in addrs.items():
            if iface_name in stats:
                stat = stats[iface_name]
                io = io_counters.get(iface_name)
                
                ipv4_addr = None
                for addr in addr_list:
                    if addr.family.name == 'AF_INET':
                        ipv4_addr = addr.address
                        break
                
                interfaces.append({
                    'name': iface_name,
                    'ip_address': ipv4_addr,
                    'is_up': stat.isup,
                    'speed_mbps': stat.speed,
                    'bytes_sent': io.bytes_sent if io else 0,
                    'bytes_recv': io.bytes_recv if io else 0
                })
        
        return interfaces
    
    def get_connections(self) -> dict:
        """활성 네트워크 연결 수 반환"""
        try:
            connections = psutil.net_connections(kind='inet')
            established = sum(1 for c in connections if c.status == 'ESTABLISHED')
            listening = sum(1 for c in connections if c.status == 'LISTEN')
            return {
                'total': len(connections),
                'established': established,
                'listening': listening
            }
        except (psutil.AccessDenied, PermissionError):
            return {
                'total': 0,
                'established': 0,
                'listening': 0
            }
    
    def get_stats(self) -> dict:
        """네트워크 전체 통계 반환"""
        return {
            'io_counters': self.get_io_counters(),
            'io_speed': self.get_io_speed(),
            'interfaces': self.get_interfaces(),
            'connections': self.get_connections()
        }
