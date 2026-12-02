import gradio as gr
import qrcode
import time
import threading
import webbrowser
import pyperclip
from datetime import datetime
import socket
import struct
from pyngrok import ngrok, conf
import os
import sys

# ==========================================
# 全局状态与时间校准
# ==========================================
LATEST_QR_DATA = ""
LATEST_FRONTEND_TIME = 0.0  
LATEST_BACKEND_TIME = 0.0   
TIME_OFFSET = 0.0           

def sync_network_time():
    global TIME_OFFSET
    print("[Time Sync] 正在获取网络标准时间校准系统...")
    ntp_servers = ["ntp.aliyun.com", "time.windows.com", "pool.ntp.org"]
    for server in ntp_servers:
        try:
            client = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            client.settimeout(3.0)
            msg = b'\x1b' + 47 * b'\0'
            client.sendto(msg, (server, 123))
            msg, address = client.recvfrom(1024)
            t = struct.unpack("!12I", msg)[10]
            real_time = t - 2208988800
            local_time = time.time()
            TIME_OFFSET = real_time - local_time
            print(f"[Time Sync] NTP 校准成功！数据源: {server}")
            print(f"[Time Sync] 系统时间偏移量: {TIME_OFFSET:.3f} 秒")
            return
        except Exception as e:
            print(f"[Time Sync] NTP ({server}) 失败: {e}")

    print("[Time Sync] 所有 NTP 服务器均校准失败，将使用本地系统时间 (偏移量 0)。")
    TIME_OFFSET = 0.0

def get_real_time():
    return time.time() + TIME_OFFSET

# ==========================================
# 自定义 CSS：仅隐藏涉及中间变量的组件
# ==========================================
CSS = """
#hidden_qr_data { display: none !important; }
#hidden_qr_time { display: none !important; }
#hidden_submit_btn { display: none !important; }
"""

# ==========================================
# 前端 UI 容器 (适配 html5-qrcode)
# ==========================================
JS_SCANNER_HTML = """
<div id="qr-reader" style="width:100%; max-width:500px; margin:auto; border: 2px solid #ccc; border-radius: 8px; overflow: hidden; background-color: #000;"></div>
<div id="qr-status-container">
    <div id="qr-status" style="text-align:center; margin-top:15px; font-size: 16px; font-weight: bold; color:gray;">等待页面加载...</div>
</div>
"""

# ==========================================
# 动态注入的 JavaScript 逻辑 (使用 html5-qrcode)
# ==========================================
JS_CODE = """
function() {
    window.latestScannedQR = "";
    window.latestScanTime = 0;
    
    const statusEl = document.getElementById('qr-status');
    function updateStatus(msg, isError=false) {
        console.log("[JS Debug] " + msg);
        if (statusEl) {
            statusEl.innerText = msg;
            statusEl.style.color = isError ? "red" : "gray";
        }
    }

    updateStatus("开始加载扫码引擎...");
    let script = document.createElement('script');
    // 换用 html5-qrcode，解决安卓浏览器拦截跨域 Worker 的问题
    script.src = "https://unpkg.com/html5-qrcode@2.3.8/html5-qrcode.min.js";
    
    script.onload = () => {
        updateStatus("引擎加载完成，正在请求摄像头...");
        initScanner();
    };
    
    document.head.appendChild(script);

    function initScanner() {
        if (typeof Html5Qrcode === 'undefined') {
            setTimeout(initScanner, 500);
            return;
        }
        
        const html5QrCode = new Html5Qrcode("qr-reader");
        
        // 配置扫描框大小和帧率
        const config = { 
            fps: 10, 
            qrbox: { width: 250, height: 250 }
        };

        html5QrCode.start(
            { facingMode: "environment" }, // 强制调用后置摄像头
            config,
            (decodedText, decodedResult) => {
                if(window.latestScannedQR !== decodedText) {
                    window.latestScannedQR = decodedText;
                    window.latestScanTime = Math.floor(Date.now() / 1000);
                    
                    updateStatus("扫描成功！正在同步...");
                    
                    let btn = document.querySelector('#hidden_submit_btn');
                    if (!btn) return;
                    if (btn.tagName.toLowerCase() !== 'button') {
                        let innerBtn = btn.querySelector('button');
                        if (innerBtn) btn = innerBtn;
                    }
                    btn.click();
                }
            },
            (errorMessage) => {
                // 扫描过程中的常规失败（如未对准、画面模糊等），静默忽略即可
            }
        ).then(() => {
            updateStatus("摄像头已就绪，请对准二维码");
        }).catch((err) => {
            updateStatus("摄像头调用失败: " + err, true);
        });
    }
}
"""

def receive_data_from_js(qr_data, frontend_time_str):
    global LATEST_QR_DATA, LATEST_FRONTEND_TIME, LATEST_BACKEND_TIME
    
    if qr_data and qr_data != LATEST_QR_DATA:
        LATEST_QR_DATA = qr_data
        try:
            LATEST_FRONTEND_TIME = float(frontend_time_str)
        except:
            LATEST_FRONTEND_TIME = get_real_time()
        LATEST_BACKEND_TIME = get_real_time()
        
    ft_str = datetime.fromtimestamp(LATEST_FRONTEND_TIME).strftime('%Y-%m-%d %H:%M:%S') if LATEST_FRONTEND_TIME else "暂无数据"
    bt_str = datetime.fromtimestamp(LATEST_BACKEND_TIME).strftime('%Y-%m-%d %H:%M:%S') if LATEST_BACKEND_TIME else "暂无数据"
    
    return ft_str, bt_str

def update_receiver():
    if not LATEST_QR_DATA:
        return None, "等待发送端数据..."
    
    current_real_time = get_real_time()
    elapsed_seconds = int(current_real_time - LATEST_FRONTEND_TIME)
    
    if elapsed_seconds < 0:
        elapsed_seconds = 0
        
    countdown_text = f"{elapsed_seconds} 秒"
    
    try:
        qr = qrcode.QRCode(version=1, box_size=10, border=4)
        qr.add_data(LATEST_QR_DATA)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        return img.get_image(), countdown_text
    except Exception as e:
        return None, "二维码生成异常"

def start_ngrok_and_open_browser(port):
    try:
        # 优先使用环境变量中的 authtoken，避免把个人令牌写进代码或全局配置
        if os.environ.get("NGROK_AUTHTOKEN"):
            ngrok.set_auth_token(os.environ["NGROK_AUTHTOKEN"])

        ngrok_path_kwargs = {}
        if sys.platform == "darwin":
            if os.path.exists("/opt/homebrew/bin/ngrok"):
                ngrok_path_kwargs["ngrok_path"] = "/opt/homebrew/bin/ngrok"
            elif os.path.exists("/usr/local/bin/ngrok"):
                ngrok_path_kwargs["ngrok_path"] = "/usr/local/bin/ngrok"

        ngrok_conf = conf.PyngrokConfig(region="ap", **ngrok_path_kwargs)
        http_tunnel = ngrok.connect(port, pyngrok_config=ngrok_conf)
        public_url = http_tunnel.public_url
        
        try:
            pyperclip.copy(public_url)
        except:
            pass

        print(f"\n[隧道] 成功获取公网链接: {public_url} (已尝试复制到剪贴板)")
        time.sleep(1.5)
        webbrowser.open(f"http://127.0.0.1:{port}")
            
    except Exception as e:
        print(f"\n[隧道错误] 启动 Ngrok 时发生异常: {e}")

# ==========================================
# Gradio 界面构建
# ==========================================
with gr.Blocks(title="QR Code Relay") as demo:
    gr.Markdown("## 二维码实时中继系统")
    
    with gr.Tabs():
        with gr.Tab("发送端"):
            gr.Markdown("请对准待扫描的二维码，将二维码放入中间的方框内：")
            gr.HTML(JS_SCANNER_HTML)
            
            with gr.Row():
                frontend_time_out = gr.Textbox(label="前端发现时间", interactive=False)
                backend_time_out = gr.Textbox(label="后端接收时间", interactive=False)
            
            hidden_qr_data = gr.Textbox(elem_id="hidden_qr_data")
            hidden_qr_time = gr.Textbox(elem_id="hidden_qr_time")
            hidden_submit_btn = gr.Button("Submit", elem_id="hidden_submit_btn")
            
            js_sync_code = """
            () => {
                return [window.latestScannedQR, window.latestScanTime.toString()];
            }
            """
            
            hidden_submit_btn.click(
                fn=receive_data_from_js,
                inputs=[hidden_qr_data, hidden_qr_time],
                outputs=[frontend_time_out, backend_time_out],
                js=js_sync_code
            )
            
        with gr.Tab("接收端"):
            gr.Markdown("自动拉取最新二维码（每秒刷新）")
            qr_output = gr.Image(label="实时二维码", interactive=False)
            countdown_out = gr.Textbox(label="距更新已过时间 (秒)", interactive=False)
            
            timer = gr.Timer(value=1)
            timer.tick(fn=update_receiver, inputs=None, outputs=[qr_output, countdown_out])

    demo.load(None, None, None, js=JS_CODE)

if __name__ == "__main__":
    PORT = 7860
    sync_network_time()
    tunnel_thread = threading.Thread(target=start_ngrok_and_open_browser, args=(PORT,), daemon=True)
    tunnel_thread.start()
    print(f"[启动] 正在启动 Gradio 服务，监听 127.0.0.1:{PORT}...")
    demo.launch(server_name="127.0.0.1", server_port=PORT, share=False, css=CSS)