"""
메모리 모니터링 모듈
"""
import psutil

class MemoryMonitor:
    """메모리 리소스 모니터링 클래스"""
    
    def get_virtual_memory(self) -> dict:
        """가상 메모리 (RAM) 정보 반환"""
        mem = psutil.virtual_memory()
        return {
            'total_gb': round(mem.total / (1024**3), 2),
            'available_gb': round(mem.available / (1024**3), 2),
            'used_gb': round(mem.used / (1024**3), 2),
            'free_gb': round(mem.free / (1024**3), 2),
            'percent': mem.percent,
            'total_bytes': mem.total,
            'used_bytes': mem.used
        }
    
    def get_swap_memory(self) -> dict:
        """스왑 메모리 정보 반환"""
        swap = psutil.swap_memory()
        return {
            'total_gb': round(swap.total / (1024**3), 2),
            'used_gb': round(swap.used / (1024**3), 2),
            'free_gb': round(swap.free / (1024**3), 2),
            'percent': swap.percent,
            'sin_bytes': swap.sin,
            'sout_bytes': swap.sout
        }
    
    def get_stats(self) -> dict:
        """메모리 전체 통계 반환"""
        return {
            'virtual': self.get_virtual_memory(),
            'swap': self.get_swap_memory()
        }
