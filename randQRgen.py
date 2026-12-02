import tkinter as tk
from tkinter import Label
import qrcode
import random
import string
from PIL import ImageTk

def generate_random_string(length=100):
    """生成指定长度的随机英文字母和数字字符串"""
    characters = string.ascii_letters + string.digits
    return ''.join(random.choice(characters) for _ in range(length))

def create_qr_image_tk(data, box_size=10, border=4):
    """
    根据数据生成 QR Code 并转换为 Tkinter 兼容的 PhotoImage
    """
    # 1. 创建 QRCode 实例
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=box_size,
        border=border,
    )
    qr.add_data(data)
    qr.make(fit=True)

    # 2. 生成 PIL Image 对象 (RGB模式)
    img_pil = qr.make_image(fill_color="black", back_color="white").convert('RGB')
    
    # 3. 转换为 Tkinter 兼容的 PhotoImage
    # 使用 ImageTk.PhotoImage 是处理 PIL 图像到 Tkinter 转换的标准方式
    photo = ImageTk.PhotoImage(image=img_pil)
    
    return photo

class QRApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Random QR Code Generator")
        # 设置窗口大小，适应 QR Code 显示
        self.root.geometry("400x450")
        
        # 标签用于显示 QR Code
        self.qr_label = Label(root)
        self.qr_label.pack(pady=20)
        
        # 标签用于显示当前 QR Code 的内容文本（可选，方便调试查看）
        self.text_label = Label(root, text="", wraplength=380, font=("Arial", 8))
        self.text_label.pack(pady=10)
        
        # 初始生成
        self.update_qr()
        
    def update_qr(self):
        """生成新的 QR Code 并更新界面"""
        # 1. 生成随机内容
        random_content = generate_random_string(100)
        
        try:
            # 2. 生成 QR Code 图像 (Tkinter PhotoImage)
            photo_image = create_qr_image_tk(random_content)
            
            # 3. 更新 UI
            self.qr_label.config(image=photo_image)
            # 显示部分内容以便确认变化
            self.text_label.config(text=f"Content: {random_content[:30]}...") 
            
            # 重要：保持对 image 对象的引用，防止被垃圾回收
            self.qr_label.image = photo_image
            
        except Exception as e:
            print(f"Error generating QR code: {e}")
            import traceback
            traceback.print_exc()
            
        # 4. 设置定时器，5000毫秒（5秒）后再次调用本函数
        self.root.after(5000, self.update_qr)

if __name__ == "__main__":
    root = tk.Tk()
    app = QRApp(root)
    root.mainloop()