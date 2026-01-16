"""
CPU 모니터링 모듈
"""
import psutil
import platform

class CPUMonitor:
    """CPU 리소스 모니터링 클래스"""
    
    def __init__(self):
        self.wmi_available = False
        self.ohm_available = False
        self._init_temperature_monitor()
    
    def _init_temperature_monitor(self):
        """온도 모니터링 초기화 (Windows)"""
        if platform.system() == 'Windows':
            try:
                import wmi
                self.wmi = wmi.WMI(namespace="root\\OpenHardwareMonitor")
                self.ohm_available = True
            except Exception:
                try:
                    import wmi
                    self.wmi = wmi.WMI()
                    self.wmi_available = True
                except Exception:
                    pass
    
    def get_usage(self) -> dict:
        """CPU 사용률 정보 반환"""
        return {
            'percent': psutil.cpu_percent(interval=0),
            'per_cpu': psutil.cpu_percent(interval=0, percpu=True),
            'count_logical': psutil.cpu_count(logical=True),
            'count_physical': psutil.cpu_count(logical=False)
        }
    
    def get_frequency(self) -> dict:
        """CPU 주파수 정보 반환"""
        freq = psutil.cpu_freq()
        if freq:
            return {
                'current': round(freq.current, 2),
                'min': round(freq.min, 2) if freq.min else 0,
                'max': round(freq.max, 2) if freq.max else 0
            }
        return {'current': 0, 'min': 0, 'max': 0}
    
    def get_temperature(self) -> dict:
        """CPU 온도 정보 반환"""
        temp = None
        
        if platform.system() == 'Windows':
            temp = self._get_windows_temperature()
        else:
            # Linux/macOS
            try:
                temps = psutil.sensors_temperatures()
                if 'coretemp' in temps:
                    temp = temps['coretemp'][0].current
                elif temps:
                    first_sensor = list(temps.values())[0]
                    if first_sensor:
                        temp = first_sensor[0].current
            except Exception:
                pass
        
        return {
            'celsius': round(temp, 1) if temp else None,
            'available': temp is not None
        }
    
    def _get_windows_temperature(self) -> float:
        """Windows에서 CPU 온도 가져오기"""
        temp = None
        
        # Open Hardware Monitor 사용 시도
        if self.ohm_available:
            try:
                sensors = self.wmi.Sensor()
                for sensor in sensors:
                    if sensor.SensorType == 'Temperature' and 'CPU' in sensor.Name:
                        temp = float(sensor.Value)
                        break
            except Exception:
                pass
        
        # WMI 기본 방법 시도 (일부 시스템에서만 작동)
        if temp is None and self.wmi_available:
            try:
                temps = self.wmi.MSAcpi_ThermalZoneTemperature()
                if temps:
                    # 켈빈을 섭씨로 변환
                    kelvin = temps[0].CurrentTemperature / 10.0
                    temp = kelvin - 273.15
            except Exception:
                pass
        
        return temp
    
    def get_stats(self) -> dict:
        """CPU 전체 통계 반환"""
        return {
            'usage': self.get_usage(),
            'frequency': self.get_frequency(),
            'temperature': self.get_temperature(),
            'load_avg': self._get_load_average()
        }
    
    def _get_load_average(self) -> list:
        """시스템 로드 평균 반환"""
        try:
            return list(psutil.getloadavg())
        except (AttributeError, OSError):
            # Windows에서는 지원되지 않음
            return [0, 0, 0]
