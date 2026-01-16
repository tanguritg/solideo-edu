/**
 * 시스템 리소스 모니터 - 대시보드 JavaScript
 * Socket.IO 기반 실시간 데이터 업데이트 + Chart.js 시각화
 */

// ===== 전역 변수 =====
let socket;
let charts = {};
let historyData = {
    cpu: [],
    gpu: [],
    memory: [],
    network: { download: [], upload: [] }
};
const MAX_DATA_POINTS = 60;

// ===== 초기화 =====
document.addEventListener('DOMContentLoaded', () => {
    initializeSocket();
    initializeCharts();
    initializeEventListeners();
    updateCurrentTime();
    setInterval(updateCurrentTime, 1000);
    checkRecentReports();
});

// ===== Socket.IO 초기화 =====
function initializeSocket() {
    socket = io();

    socket.on('connect', () => {
        updateConnectionStatus('connected', '연결됨');
        console.log('서버에 연결되었습니다.');
    });

    socket.on('disconnect', () => {
        updateConnectionStatus('disconnected', '연결 끊김');
        console.log('서버 연결이 끊어졌습니다.');
    });

    socket.on('connected', (data) => {
        console.log(data.message);
    });

    socket.on('system_data', (data) => {
        updateDashboard(data);
    });

    socket.on('pdf_status', (status) => {
        updatePdfStatus(status);
    });
}

// ===== 연결 상태 업데이트 =====
function updateConnectionStatus(status, text) {
    const statusElement = document.getElementById('connectionStatus');
    const dot = statusElement.querySelector('.status-dot');
    const textEl = statusElement.querySelector('.status-text');

    dot.className = 'status-dot ' + status;
    textEl.textContent = text;
}

// ===== 현재 시간 업데이트 =====
function updateCurrentTime() {
    const now = new Date();
    const timeStr = now.toLocaleString('ko-KR', {
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit',
        hour12: false
    });
    document.getElementById('currentTime').textContent = timeStr;
}

// ===== Chart.js 초기화 =====
function initializeCharts() {
    const chartOptions = {
        responsive: true,
        maintainAspectRatio: false,
        animation: {
            duration: 300
        },
        plugins: {
            legend: {
                display: false
            }
        },
        scales: {
            x: {
                display: false
            },
            y: {
                display: false,
                min: 0,
                max: 100
            }
        }
    };

    // CPU 미니 차트
    charts.cpuMini = new Chart(document.getElementById('cpuMiniChart'), {
        type: 'line',
        data: {
            labels: [],
            datasets: [{
                data: [],
                borderColor: '#00d4ff',
                backgroundColor: 'rgba(0, 212, 255, 0.1)',
                fill: true,
                tension: 0.4,
                pointRadius: 0,
                borderWidth: 2
            }]
        },
        options: chartOptions
    });

    // GPU 미니 차트
    charts.gpuMini = new Chart(document.getElementById('gpuMiniChart'), {
        type: 'line',
        data: {
            labels: [],
            datasets: [{
                data: [],
                borderColor: '#4ecdc4',
                backgroundColor: 'rgba(78, 205, 196, 0.1)',
                fill: true,
                tension: 0.4,
                pointRadius: 0,
                borderWidth: 2
            }]
        },
        options: chartOptions
    });

    // 메모리 미니 차트
    charts.memoryMini = new Chart(document.getElementById('memoryMiniChart'), {
        type: 'line',
        data: {
            labels: [],
            datasets: [{
                data: [],
                borderColor: '#ff6b6b',
                backgroundColor: 'rgba(255, 107, 107, 0.1)',
                fill: true,
                tension: 0.4,
                pointRadius: 0,
                borderWidth: 2
            }]
        },
        options: chartOptions
    });

    // 네트워크 미니 차트
    charts.networkMini = new Chart(document.getElementById('networkMiniChart'), {
        type: 'line',
        data: {
            labels: [],
            datasets: [
                {
                    data: [],
                    borderColor: '#6c5ce7',
                    backgroundColor: 'rgba(108, 92, 231, 0.1)',
                    fill: true,
                    tension: 0.4,
                    pointRadius: 0,
                    borderWidth: 2
                },
                {
                    data: [],
                    borderColor: '#fd79a8',
                    backgroundColor: 'rgba(253, 121, 168, 0.1)',
                    fill: true,
                    tension: 0.4,
                    pointRadius: 0,
                    borderWidth: 2
                }
            ]
        },
        options: {
            ...chartOptions,
            scales: {
                x: { display: false },
                y: { display: false, min: 0 }
            }
        }
    });

    // 대형 CPU 차트
    charts.cpu = new Chart(document.getElementById('cpuChart'), {
        type: 'line',
        data: {
            labels: [],
            datasets: [{
                label: 'CPU 사용률',
                data: [],
                borderColor: '#00d4ff',
                backgroundColor: 'rgba(0, 212, 255, 0.2)',
                fill: true,
                tension: 0.4,
                pointRadius: 0,
                borderWidth: 2
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            animation: {
                duration: 300
            },
            plugins: {
                legend: {
                    display: true,
                    position: 'top',
                    labels: {
                        color: '#a0a0b8',
                        font: { size: 12 }
                    }
                }
            },
            scales: {
                x: {
                    display: true,
                    grid: {
                        color: 'rgba(255, 255, 255, 0.05)'
                    },
                    ticks: {
                        color: '#6c6c7e',
                        maxTicksLimit: 10
                    }
                },
                y: {
                    display: true,
                    min: 0,
                    max: 100,
                    grid: {
                        color: 'rgba(255, 255, 255, 0.05)'
                    },
                    ticks: {
                        color: '#6c6c7e',
                        callback: (value) => value + '%'
                    }
                }
            }
        }
    });

    // 대형 네트워크 차트
    charts.network = new Chart(document.getElementById('networkChart'), {
        type: 'line',
        data: {
            labels: [],
            datasets: [
                {
                    label: '다운로드 (KB/s)',
                    data: [],
                    borderColor: '#6c5ce7',
                    backgroundColor: 'rgba(108, 92, 231, 0.2)',
                    fill: true,
                    tension: 0.4,
                    pointRadius: 0,
                    borderWidth: 2
                },
                {
                    label: '업로드 (KB/s)',
                    data: [],
                    borderColor: '#fd79a8',
                    backgroundColor: 'rgba(253, 121, 168, 0.2)',
                    fill: true,
                    tension: 0.4,
                    pointRadius: 0,
                    borderWidth: 2
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            animation: {
                duration: 300
            },
            plugins: {
                legend: {
                    display: true,
                    position: 'top',
                    labels: {
                        color: '#a0a0b8',
                        font: { size: 12 }
                    }
                }
            },
            scales: {
                x: {
                    display: true,
                    grid: {
                        color: 'rgba(255, 255, 255, 0.05)'
                    },
                    ticks: {
                        color: '#6c6c7e',
                        maxTicksLimit: 10
                    }
                },
                y: {
                    display: true,
                    min: 0,
                    grid: {
                        color: 'rgba(255, 255, 255, 0.05)'
                    },
                    ticks: {
                        color: '#6c6c7e'
                    }
                }
            }
        }
    });
}

// ===== 대시보드 업데이트 =====
function updateDashboard(data) {
    const timestamp = new Date().toLocaleTimeString('ko-KR', {
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit',
        hour12: false
    });

    // CPU 업데이트
    updateCPU(data.cpu, timestamp);

    // GPU 업데이트
    updateGPU(data.gpu, timestamp);

    // 메모리 업데이트
    updateMemory(data.memory, timestamp);

    // 디스크 업데이트
    updateDisk(data.disk);

    // 네트워크 업데이트
    updateNetwork(data.network, timestamp);

    // 온도 업데이트
    updateTemperature(data.cpu, data.gpu);
}

// ===== CPU 업데이트 =====
function updateCPU(cpuData, timestamp) {
    const percent = cpuData.usage.percent;

    document.getElementById('cpuPercent').textContent = Math.round(percent);
    document.getElementById('cpuCores').textContent = `${cpuData.usage.count_physical}C / ${cpuData.usage.count_logical}T`;
    document.getElementById('cpuFreq').textContent = `${cpuData.frequency.current} MHz`;

    if (cpuData.temperature.available) {
        document.getElementById('cpuTemp').textContent = `${cpuData.temperature.celsius}°C`;
    } else {
        document.getElementById('cpuTemp').textContent = 'N/A';
    }

    // 히스토리 데이터 업데이트
    historyData.cpu.push(percent);
    if (historyData.cpu.length > MAX_DATA_POINTS) {
        historyData.cpu.shift();
    }

    // 미니 차트 업데이트
    updateChartData(charts.cpuMini, timestamp, percent);

    // 대형 차트 업데이트
    updateChartData(charts.cpu, timestamp, percent);
}

// ===== GPU 업데이트 =====
function updateGPU(gpuData, timestamp) {
    if (!gpuData.available || gpuData.gpus.length === 0) {
        document.getElementById('gpuPercent').textContent = 'N/A';
        document.getElementById('gpuUnit').textContent = '';
        document.getElementById('gpuName').textContent = 'GPU 없음';
        document.getElementById('gpuMemory').textContent = '-';
        document.getElementById('gpuTemp').textContent = 'N/A';
        return;
    }

    const gpu = gpuData.gpus[0];

    document.getElementById('gpuPercent').textContent = Math.round(gpu.utilization);
    document.getElementById('gpuUnit').textContent = '%';
    document.getElementById('gpuName').textContent = gpu.name.substring(0, 20);
    document.getElementById('gpuMemory').textContent = `${gpu.memory_used_gb} / ${gpu.memory_total_gb} GB`;

    if (gpu.temperature !== null) {
        document.getElementById('gpuTemp').textContent = `${gpu.temperature}°C`;
    } else {
        document.getElementById('gpuTemp').textContent = 'N/A';
    }

    // 히스토리 데이터 업데이트
    historyData.gpu.push(gpu.utilization);
    if (historyData.gpu.length > MAX_DATA_POINTS) {
        historyData.gpu.shift();
    }

    // 미니 차트 업데이트
    updateChartData(charts.gpuMini, timestamp, gpu.utilization);
}

// ===== 메모리 업데이트 =====
function updateMemory(memoryData, timestamp) {
    const virtual = memoryData.virtual;

    document.getElementById('memoryPercent').textContent = Math.round(virtual.percent);
    document.getElementById('memoryUsed').textContent = `${virtual.used_gb} GB`;
    document.getElementById('memoryTotal').textContent = `${virtual.total_gb} GB`;
    document.getElementById('memoryFree').textContent = `${virtual.available_gb} GB`;

    // 히스토리 데이터 업데이트
    historyData.memory.push(virtual.percent);
    if (historyData.memory.length > MAX_DATA_POINTS) {
        historyData.memory.shift();
    }

    // 미니 차트 업데이트
    updateChartData(charts.memoryMini, timestamp, virtual.percent);
}

// ===== 디스크 업데이트 =====
function updateDisk(diskData) {
    const container = document.getElementById('diskPartitions');
    container.innerHTML = '';

    diskData.partitions.forEach(partition => {
        const item = document.createElement('div');
        item.className = 'partition-item';
        item.innerHTML = `
            <div class="partition-header">
                <span class="partition-name">${partition.mountpoint}</span>
                <span class="partition-usage">${partition.used_gb} / ${partition.total_gb} GB</span>
            </div>
            <div class="partition-bar">
                <div class="partition-fill" style="width: ${partition.percent}%"></div>
            </div>
        `;
        container.appendChild(item);
    });

    document.getElementById('diskRead').textContent = `${diskData.io_speed.read_speed_mb} MB/s`;
    document.getElementById('diskWrite').textContent = `${diskData.io_speed.write_speed_mb} MB/s`;
}

// ===== 네트워크 업데이트 =====
function updateNetwork(networkData, timestamp) {
    const speed = networkData.io_speed;
    const counters = networkData.io_counters;
    const connections = networkData.connections;

    document.getElementById('downloadSpeed').textContent = speed.download_speed_kb.toFixed(1);
    document.getElementById('uploadSpeed').textContent = speed.upload_speed_kb.toFixed(1);
    document.getElementById('netConnections').textContent = connections.established;
    document.getElementById('totalRecv').textContent = `${(counters.bytes_recv / (1024 ** 3)).toFixed(2)} GB`;
    document.getElementById('totalSent').textContent = `${(counters.bytes_sent / (1024 ** 3)).toFixed(2)} GB`;

    // 히스토리 데이터 업데이트
    historyData.network.download.push(speed.download_speed_kb);
    historyData.network.upload.push(speed.upload_speed_kb);
    if (historyData.network.download.length > MAX_DATA_POINTS) {
        historyData.network.download.shift();
        historyData.network.upload.shift();
    }

    // 미니 차트 업데이트 (두 개의 데이터셋)
    updateNetworkMiniChart(timestamp, speed.download_speed_kb, speed.upload_speed_kb);

    // 대형 차트 업데이트
    updateNetworkChart(timestamp, speed.download_speed_kb, speed.upload_speed_kb);
}

// ===== 온도 업데이트 =====
function updateTemperature(cpuData, gpuData) {
    // CPU 온도
    if (cpuData.temperature.available) {
        const cpuTemp = cpuData.temperature.celsius;
        document.getElementById('cpuTempGauge').textContent = `${cpuTemp}°C`;
        document.getElementById('cpuTempFill').style.width = `${Math.min(cpuTemp, 100)}%`;
    } else {
        document.getElementById('cpuTempGauge').textContent = 'N/A';
        document.getElementById('cpuTempFill').style.width = '0%';
    }

    // GPU 온도
    if (gpuData.available && gpuData.gpus.length > 0 && gpuData.gpus[0].temperature !== null) {
        const gpuTemp = gpuData.gpus[0].temperature;
        document.getElementById('gpuTempGauge').textContent = `${gpuTemp}°C`;
        document.getElementById('gpuTempFill').style.width = `${Math.min(gpuTemp, 100)}%`;
    } else {
        document.getElementById('gpuTempGauge').textContent = 'N/A';
        document.getElementById('gpuTempFill').style.width = '0%';
    }
}

// ===== 차트 데이터 업데이트 헬퍼 =====
function updateChartData(chart, label, value) {
    chart.data.labels.push(label);
    chart.data.datasets[0].data.push(value);

    if (chart.data.labels.length > MAX_DATA_POINTS) {
        chart.data.labels.shift();
        chart.data.datasets[0].data.shift();
    }

    chart.update('none');
}

function updateNetworkMiniChart(label, download, upload) {
    const chart = charts.networkMini;

    chart.data.labels.push(label);
    chart.data.datasets[0].data.push(download);
    chart.data.datasets[1].data.push(upload);

    if (chart.data.labels.length > MAX_DATA_POINTS) {
        chart.data.labels.shift();
        chart.data.datasets[0].data.shift();
        chart.data.datasets[1].data.shift();
    }

    chart.update('none');
}

function updateNetworkChart(label, download, upload) {
    const chart = charts.network;

    chart.data.labels.push(label);
    chart.data.datasets[0].data.push(download);
    chart.data.datasets[1].data.push(upload);

    if (chart.data.labels.length > MAX_DATA_POINTS) {
        chart.data.labels.shift();
        chart.data.datasets[0].data.shift();
        chart.data.datasets[1].data.shift();
    }

    chart.update('none');
}

// ===== 이벤트 리스너 초기화 =====
function initializeEventListeners() {
    // PDF 생성 버튼
    document.getElementById('generatePdfBtn').addEventListener('click', () => {
        startPdfGeneration();
    });

    // 모달 닫기 버튼
    document.getElementById('closeModalBtn').addEventListener('click', () => {
        closePdfModal();
    });
}

// ===== PDF 생성 =====
function startPdfGeneration() {
    fetch('/api/generate-pdf', { method: 'POST' })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                document.getElementById('pdfModal').classList.add('active');
            } else {
                alert(data.message);
            }
        })
        .catch(error => {
            console.error('PDF 생성 요청 실패:', error);
            alert('PDF 생성 요청에 실패했습니다.');
        });
}

function updatePdfStatus(status) {
    document.getElementById('progressFill').style.width = `${status.progress}%`;
    document.getElementById('progressText').textContent = `${status.progress}%`;
    document.getElementById('statusMessage').textContent = status.message;

    const modal = document.getElementById('pdfModal');
    const actions = document.getElementById('modalActions');

    if (!modal.classList.contains('active') && status.generating) {
        modal.classList.add('active');
    }

    if (status.progress === 100 && status.filename) {
        actions.style.display = 'flex';
        const downloadBtn = document.getElementById('downloadPdfBtn');
        downloadBtn.href = `/api/download-pdf/${status.filename}`;
    } else {
        actions.style.display = 'none';
    }
}

function closePdfModal() {
    document.getElementById('pdfModal').classList.remove('active');
    document.getElementById('modalActions').style.display = 'none';
    document.getElementById('progressFill').style.width = '0%';
    document.getElementById('progressText').textContent = '0%';
    document.getElementById('statusMessage').textContent = '준비 중...';
}

function checkRecentReports() {
    fetch('/api/pdf-list')
        .then(response => response.json())
        .then(data => {
            if (data.length > 0) {
                const latest = data[0];
                updatePdfStatus({
                    generating: false,
                    progress: 100,
                    message: `최근 보고서: ${latest.filename}`,
                    filename: latest.filename
                });
            }
        })
        .catch(console.error);
}
