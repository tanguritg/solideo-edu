"""
GPU 모니터링 모듈 (NVIDIA GPU)
"""

class GPUMonitor:
    """NVIDIA GPU 리소스 모니터링 클래스"""
    
    def __init__(self):
        self.available = False
        self.gpu_count = 0
        self._init_gpu()
    
    def _init_gpu(self):
        """GPU 모니터링 초기화"""
        try:
            import pynvml
            pynvml.nvmlInit()
            self.gpu_count = pynvml.nvmlDeviceGetCount()
            self.available = self.gpu_count > 0
            self.pynvml = pynvml
        except Exception:
            try:
                import GPUtil
                gpus = GPUtil.getGPUs()
                self.gpu_count = len(gpus)
                self.available = self.gpu_count > 0
                self.GPUtil = GPUtil
                self.pynvml = None
            except Exception:
                self.available = False
    
    def get_stats(self) -> dict:
        """GPU 전체 통계 반환"""
        if not self.available:
            return {
                'available': False,
                'gpus': []
            }
        
        gpus = []
        
        if hasattr(self, 'pynvml') and self.pynvml:
            gpus = self._get_stats_pynvml()
        elif hasattr(self, 'GPUtil'):
            gpus = self._get_stats_gputil()
        
        return {
            'available': True,
            'gpu_count': self.gpu_count,
            'gpus': gpus
        }
    
    def _get_stats_pynvml(self) -> list:
        """pynvml을 사용하여 GPU 정보 수집"""
        gpus = []
        
        try:
            for i in range(self.gpu_count):
                handle = self.pynvml.nvmlDeviceGetHandleByIndex(i)
                
                # GPU 이름
                name = self.pynvml.nvmlDeviceGetName(handle)
                if isinstance(name, bytes):
                    name = name.decode('utf-8')
                
                # 사용률
                try:
                    util = self.pynvml.nvmlDeviceGetUtilizationRates(handle)
                    gpu_util = util.gpu
                    memory_util = util.memory
                except Exception:
                    gpu_util = 0
                    memory_util = 0
                
                # 메모리
                try:
                    mem_info = self.pynvml.nvmlDeviceGetMemoryInfo(handle)
                    memory_total = round(mem_info.total / (1024**3), 2)
                    memory_used = round(mem_info.used / (1024**3), 2)
                    memory_free = round(mem_info.free / (1024**3), 2)
                except Exception:
                    memory_total = 0
                    memory_used = 0
                    memory_free = 0
                
                # 온도
                try:
                    temp = self.pynvml.nvmlDeviceGetTemperature(
                        handle, self.pynvml.NVML_TEMPERATURE_GPU
                    )
                except Exception:
                    temp = None
                
                # 팬 속도
                try:
                    fan_speed = self.pynvml.nvmlDeviceGetFanSpeed(handle)
                except Exception:
                    fan_speed = None
                
                # 전력 사용량
                try:
                    power = self.pynvml.nvmlDeviceGetPowerUsage(handle) / 1000.0
                    power_limit = self.pynvml.nvmlDeviceGetPowerManagementLimit(handle) / 1000.0
                except Exception:
                    power = None
                    power_limit = None
                
                gpus.append({
                    'id': i,
                    'name': name,
                    'utilization': gpu_util,
                    'memory_utilization': memory_util,
                    'memory_total_gb': memory_total,
                    'memory_used_gb': memory_used,
                    'memory_free_gb': memory_free,
                    'temperature': temp,
                    'fan_speed': fan_speed,
                    'power_usage': round(power, 1) if power else None,
                    'power_limit': round(power_limit, 1) if power_limit else None
                })
        except Exception as e:
            print(f"GPU 정보 수집 오류: {e}")
        
        return gpus
    
    def _get_stats_gputil(self) -> list:
        """GPUtil을 사용하여 GPU 정보 수집"""
        gpus = []
        
        try:
            gpu_list = self.GPUtil.getGPUs()
            
            for gpu in gpu_list:
                gpus.append({
                    'id': gpu.id,
                    'name': gpu.name,
                    'utilization': round(gpu.load * 100, 1),
                    'memory_utilization': round(gpu.memoryUtil * 100, 1) if gpu.memoryUtil else 0,
                    'memory_total_gb': round(gpu.memoryTotal / 1024, 2),
                    'memory_used_gb': round(gpu.memoryUsed / 1024, 2),
                    'memory_free_gb': round(gpu.memoryFree / 1024, 2),
                    'temperature': gpu.temperature,
                    'fan_speed': None,
                    'power_usage': None,
                    'power_limit': None
                })
        except Exception as e:
            print(f"GPU 정보 수집 오류 (GPUtil): {e}")
        
        return gpus
    
    def cleanup(self):
        """리소스 정리"""
        if hasattr(self, 'pynvml') and self.pynvml:
            try:
                self.pynvml.nvmlShutdown()
            except Exception:
                pass
