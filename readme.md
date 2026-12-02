# ykt-qrshare

把一个设备上显示的二维码，实时中继到另一个设备上显示。最初为雨课堂（`ykt`）课堂二维码设计：课程签到、答题等二维码只在手机上出现，需要在电脑上展示或用另一台设备扫时，方便中转。

用法：打开这个网页应用，用一台设备的摄像头扫一下，另一台设备的接收端就会每秒刷新出同一个二维码。

## 原理

```
手机浏览器 ──摄像头扫描──▶ Python 后端（Gradio）──QR 渲染──▶ 电脑浏览器
                                  │
                             ngrok 隧道
                                  ▲
                            手机访问公网地址
```

- **发送端**：页面用 [html5-qrcode](https://github.com/mebjas/html5-qrcode) 调用后置摄像头，识别后把文本推给后端；不需要上传图片。
- **接收端**：每秒轮询后端，把最新文本重新渲染成二维码图片，并显示距上次更新的秒数。
- **时间校准**：启动时向 NTP 服务器校时，避免手机与本机时钟不一致导致计时偏差。
- **公网访问**：通过 ngrok 建立隧道，手机扫终端打印的公网链接即可打开。

## 环境要求

- Python 3.9+
- [ngrok](https://ngrok.com/) 命令行工具（已登录或提供 authtoken）
- 浏览器（手机端需要允许摄像头权限，且页面为 HTTPS —— ngrok 提供的就是 HTTPS）

## 安装与运行

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export NGROK_AUTHTOKEN=你的令牌      # 可选，见下文
python share.py
```

### Windows

双击 `install.bat` 安装依赖，然后双击 `start.bat` 启动。

### ngrok 令牌

ngrok 需要账号令牌。可以二选一：

1. 环境变量：启动前设置 `NGROK_AUTHTOKEN`；
2. 全局配置：执行一次 `ngrok config add-authtoken <令牌>`。

程序优先读取环境变量，未设置时使用 ngrok 自身配置。

启动后会：

1. 自动打开 `http://127.0.0.1:7860`（电脑端）；
2. 在终端打印公网地址，并尝试复制到剪贴板（把该地址在手机上打开）。

## 使用

1. 电脑端打开「发送端」标签页，等待摄像头就绪（需允许摄像头权限）。
2. 手机打开 ngrok 公网地址，同样进入「发送端」，对准要中继的二维码。
3. 识别成功后，电脑端切到「接收端」标签页，即可看到同一个二维码，以及距更新时间。

> 注意：扫码只需在**一台**设备上进行。若手机不能访问该地址，也可以让电脑摄像头扫码、手机看接收端。

## 其他文件

- `randQRgen.py`：离线测试工具，用 tkinter 每 5 秒生成一个随机内容的二维码，可用来验证中继链路是否正常（Windows 下双击 `test.bat`）。
- `requirements.txt`：`gradio`、`qrcode`、`pillow`、`pyperclip`、`pyngrok`。

## 安全提示

- 通过 ngrok 暴露的页面**没有登录鉴权**，任何拿到链接的人都能看到接收端的最新二维码。
- 中继的二维码等同于签到/答题凭证，请勿把公网链接分享给他人；用完后关闭程序，隧道随之关闭。
- 不要把自己的 ngrok authtoken 提交到仓库（本项目优先从环境变量读取）。

## License

[MIT](LICENSE)
