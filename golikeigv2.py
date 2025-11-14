# -*- coding: utf-8 -*-
# Golike Instagram Ultra Pro Max - Single File GUI (Tkinter)
# Author: Copilot x Minh
# Note: Sử dụng cho mục đích học tập. Hãy tuân thủ điều khoản dịch vụ của bên thứ ba.

import os
import sys
import json
import time
import random
import threading
import queue
import traceback
import webbrowser

import requests
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

# ---------------------------
# Constants & Style
# ---------------------------

APP_NAME = "Golike Instagram Ultra Pro Max"
AUTH_FILE = "user.txt"
COOKIE_PREFIX = "COOKIEINS"  # {COOKIEINS}{account_id}.txt
BASE_URL = "https://gateway.golike.net/api"
IPIFY_URL = "https://api.ipify.org?format=json"

# Headers base (dynamic parts managed by ApiClient)
DEFAULT_HEADERS = {
    'Accept-Language': 'vi,en-US;q=0.9,en;q=0.8',
    'Referer': 'https://app.golike.net/',
    'Sec-Ch-Ua': '"Not A(Brand";v="99", "Google Chrome";v="121", "Chromium";v="121"',
    'Sec-Ch-Ua-Mobile': '?0',
    'Sec-Ch-Ua-Platform': "Windows",
    'Sec-Fetch-Dest': 'empty',
    'Sec-Fetch-Mode': 'cors',
    'Sec-Fetch-Site': 'same-site',
    'T': 'VFZSamQwOUVSVEpQVkVFd1RrRTlQUT09',
    'Content-Type': 'application/json;charset=utf-8'
}

MOBILE_UA = [
    "Mozilla/5.0 (iPhone; CPU iPhone OS 16_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Mobile/15E148 Safari/604.1",
    "Mozilla/5.0 (Linux; Android 10; SM-G975F) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Mobile Safari/537.36",
    "Mozilla/5.0 (Linux; Android 11; Pixel 4) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
]

# ---------------------------
# Utilities
# ---------------------------

def safe_read(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read().strip()
    except:
        return ""

def safe_write(path, data):
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write(data)
        return True
    except:
        return False

def ts():
    return time.strftime("%H:%M:%S")

def jitter_delay(base_delay):
    # small random jitter to reduce detectability
    if base_delay <= 0:
        return 0
    return base_delay + random.uniform(-0.25, 0.35)

# ---------------------------
# API Client
# ---------------------------

class ApiClient:
    def __init__(self, auth="", proxy=None):
        self.ses = requests.Session()
        self.auth = auth
        self.proxy = proxy
        self.user_agent = random.choice(MOBILE_UA)
        self.headers = DEFAULT_HEADERS.copy()
        if auth:
            self.headers["Authorization"] = auth
        self.headers["User-Agent"] = self.user_agent

    def _req(self, method, url, **kwargs):
        if self.proxy:
            kwargs.setdefault("proxies", {"http": self.proxy, "https": self.proxy})
        kwargs.setdefault("headers", self.headers)
        kwargs.setdefault("timeout", 15)
        r = self.ses.request(method, url, **kwargs)
        # Return JSON if possible
        try:
            return r.json()
        except:
            return {"status_code": r.status_code, "text": r.text}

    # Golike API
    def me(self):
        return self._req("GET", f"{BASE_URL}/users/me")

    def list_instagram_accounts(self):
        return self._req("GET", f"{BASE_URL}/instagram-account")

    def get_instagram_job(self, instagram_account_id):
        params = {'instagram_account_id': instagram_account_id, 'data': 'null'}
        return self._req("GET", f"{BASE_URL}/advertising/publishers/instagram/jobs", params=params)

    def complete_instagram_job(self, instagram_account_id, ads_id):
        payload = {
            'instagram_account_id': instagram_account_id,
            'instagram_users_advertising_id': ads_id,
            'async': True,
            'data': 'null',
        }
        return self._req("POST", f"{BASE_URL}/advertising/publishers/instagram/complete-jobs", json=payload)

    def skip_job_twitter_endpoint(self, ads_id, account_id, object_id, job_type):
        # original script uses twitter skip endpoint for any type. Preserve for compatibility.
        params = {
            'ads_id': ads_id,
            'account_id': account_id,
            'object_id': object_id,
            'async': 'true',
            'data': 'null',
            'type': job_type,
        }
        return self._req("POST", f"{BASE_URL}/advertising/publishers/twitter/skip-jobs", params=params)

    def get_ip(self):
        try:
            r = self.ses.get(IPIFY_URL, timeout=10)
            return r.json().get("ip", "unknown")
        except:
            return "unknown"

# ---------------------------
# Instagram Web Client
# ---------------------------

class InstagramClient:
    def __init__(self, cookie, referer="https://www.instagram.com/"):
        self.cookie = cookie
        self.referer = referer
        self.headers = {
            'accept': '*/*',
            'accept-language': 'vi,en-US;q=0.9,en;q=0.8',
            'content-type': 'application/x-www-form-urlencoded',
            'cookie': cookie,
            'origin': 'https://www.instagram.com',
            'priority': 'u=1, i',
            'referer': referer,
            'sec-ch-prefers-color-scheme': 'dark',
            'sec-fetch-dest': 'empty',
            'sec-fetch-mode': 'cors',
            'sec-fetch-site': 'same-origin',
            'user-agent': random.choice(MOBILE_UA),
            'x-asbd-id': '129477',
            'x-ig-app-id': '936619743392459',
            'x-ig-www-claim': '0',  # placeholder
            'x-instagram-ajax': '1014868636',
            'x-requested-with': 'XMLHttpRequest',
        }
        self._inject_csrf()

    def _inject_csrf(self):
        try:
            csrf = self.cookie.split('csrftoken=')[1].split(';')[0]
            self.headers['x-csrftoken'] = csrf
        except:
            # No csrftoken present: likely invalid cookie
            self.headers['x-csrftoken'] = ''

    def follow(self, user_id):
        url = f'https://www.instagram.com/api/v1/friendships/create/{user_id}/'
        data = {
            'container_module': 'profile',
            'nav_chain': 'PolarisFeedRoot:feedPage:8:topnav-link',
            'user_id': user_id,
        }
        r = requests.post(url, headers=self.headers, data=data, timeout=15)
        return r.text

    def like(self, like_id):
        url = f'https://www.instagram.com/api/v1/web/likes/{like_id}/like/'
        r = requests.post(url, headers=self.headers, timeout=15)
        return r.text

# ---------------------------
# Job Runner (Threaded)
# ---------------------------

class JobRunner(threading.Thread):
    def __init__(self, ui, api: ApiClient, account_id: int, mode: str, count: int, delay: float, cookie: str):
        super().__init__(daemon=True)
        self.ui = ui
        self.api = api
        self.account_id = account_id
        self.mode = mode  # "auto"|"follow"|"like"
        self.count = count
        self.delay = delay
        self.cookie = cookie
        self._stop = threading.Event()
        self._pause = threading.Event()
        self._pause.clear()
        self.success_jobs = 0
        self.total_earned = 0.0

    def stop(self):
        self._stop.set()

    def toggle_pause(self):
        if self._pause.is_set():
            self._pause.clear()
        else:
            self._pause.set()

    def run(self):
        ins = InstagramClient(self.cookie)

        for i in range(self.count):
            if self._stop.is_set():
                self.ui.log("Stopped by user.")
                break

            while self._pause.is_set():
                time.sleep(0.2)

            job = self.api.get_instagram_job(self.account_id)
            if not job or job.get('status') != 200 or 'data' not in job:
                self.ui.log(f"[{ts()}] No job available or API error: {job.get('message', 'unknown')}")
                self._countdown(10)
                continue

            data = job['data']
            ads_id = data.get('id')
            object_id = data.get('object_id')
            job_type = data.get('type')  # 'follow' or 'like'
            like_id = data.get('description') if job_type == 'like' else None

            # Respect mode override
            effective_type = job_type if self.mode == "auto" else self.mode

            try:
                if effective_type == 'follow':
                    resp = ins.follow(object_id)
                elif effective_type == 'like':
                    resp = ins.like(like_id)
                else:
                    self.ui.log(f"[{ts()}] Unknown job type: {effective_type}")
                    self._countdown(2)
                    continue

                self._countdown(self.delay)

                if '"status":"ok"' in resp:
                    # complete job
                    completed = self.api.complete_instagram_job(self.account_id, ads_id)
                    if completed and completed.get('success') is True:
                        price = float(completed['data'].get('prices', 0))
                        self.success_jobs += 1
                        self.total_earned += price
                        self.ui.update_stats(self.success_jobs, self.total_earned)
                        self.ui.log(f"[{ts()}] success | {effective_type} | +{price} | total {self.total_earned}")
                    else:
                        # skip job via twitter endpoint for compatibility
                        sk = self.api.skip_job_twitter_endpoint(ads_id, self.account_id, object_id, job_type)
                        self.ui.log(f"[{ts()}] complete failed -> skip: {sk.get('message', '')}")
                else:
                    if '"require_login":true' in resp:
                        self.ui.log("Cookie died. Please re-enter Instagram cookie.")
                        self.ui.on_cookie_die(self.account_id)
                        break
                    elif '"spam":true' in resp:
                        self.ui.log(f"[{ts()}] Account limited (spam) on {effective_type}.")
                    else:
                        self.ui.log(f"[{ts()}] Action failed: {resp[:200]}")

            except Exception as e:
                self.ui.log(f"[{ts()}] Error: {e}")
                self.ui.log(traceback.format_exc()[:400])

        self.ui.log(f"Job finished. Success: {self.success_jobs}, Earned: {self.total_earned}")

    def _countdown(self, seconds):
        # smooth countdown in UI
        for s in range(int(seconds), 0, -1):
            if self._stop.is_set():
                return
            while self._pause.is_set():
                time.sleep(0.25)
            self.ui.set_countdown(s)
            time.sleep(0.95)
        self.ui.set_countdown(0)

# ---------------------------
# UI (Tkinter)
# ---------------------------

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_NAME)
        self.geometry("1000x650")
        self.configure(bg="#0f0f17")
        self.resizable(True, True)

        # style
        self.style = ttk.Style(self)
        self._setup_style()

        # State
        self.api = ApiClient(auth=safe_read(AUTH_FILE))
        self.accounts = []
        self.selected_account_id = None
        self.cookie_map = {}  # account_id -> cookie str
        self.job_runner = None

        # Build UI
        self._build_layout()

        # Load user info & accounts
        self._init_data()

    def _setup_style(self):
        self.style.theme_use("clam")
        self.style.configure("TLabel", background="#0f0f17", foreground="#e5e5e5", font=("Segoe UI", 10))
        self.style.configure("Header.TLabel", font=("Segoe UI Semibold", 12), foreground="#c6f68d")
        self.style.configure("Section.TLabelframe", background="#131322", foreground="#9bd2fb")
        self.style.configure("Section.TLabelframe.Label", background="#131322", foreground="#9bd2fb", font=("Segoe UI", 11, "bold"))
        self.style.configure("TButton", background="#1e2746", foreground="#e5e5e5", font=("Segoe UI", 10))
        self.style.map("TButton", background=[("active", "#27325f")])
        self.style.configure("Treeview", background="#141824", foreground="#e5e5e5", fieldbackground="#141824", rowheight=26)
        self.style.configure("Treeview.Heading", background="#1a2032", foreground="#78e0ff", font=("Segoe UI", 10, "bold"))

    def _build_layout(self):
        # Sidebar Controls
        sidebar = tk.Frame(self, bg="#141824", width=280)
        sidebar.pack(side="left", fill="y")

        tk.Label(sidebar, text=APP_NAME, bg="#141824", fg="#9bf1a6", font=("Segoe UI", 12, "bold")).pack(pady=12)

        # Authorization
        auth_frame = ttk.LabelFrame(sidebar, text="Authorization", style="Section.TLabelframe")
        auth_frame.pack(fill="x", padx=10, pady=8)
        self.auth_entry = ttk.Entry(auth_frame)
        self.auth_entry.insert(0, self.api.auth or "")
        self.auth_entry.pack(fill="x", padx=8, pady=6)
        ttk.Button(auth_frame, text="Save & Reload", command=self.save_and_reload_auth).pack(fill="x", padx=8, pady=4)
        ttk.Button(auth_frame, text="Clear Authorization", command=self.clear_auth).pack(fill="x", padx=8, pady=4)

        # Controls
        ctrl_frame = ttk.LabelFrame(sidebar, text="Controls", style="Section.TLabelframe")
        ctrl_frame.pack(fill="x", padx=10, pady=8)

        ttk.Label(ctrl_frame, text="Job mode:").pack(anchor="w", padx=8, pady=2)
        self.mode_var = tk.StringVar(value="auto")
        ttk.OptionMenu(ctrl_frame, self.mode_var, "auto", "auto", "follow", "like").pack(fill="x", padx=8, pady=4)

        ttk.Label(ctrl_frame, text="Job count:").pack(anchor="w", padx=8, pady=2)
        self.count_var = tk.IntVar(value=10)
        ttk.Entry(ctrl_frame, textvariable=self.count_var).pack(fill="x", padx=8, pady=4)

        ttk.Label(ctrl_frame, text="Delay (s):").pack(anchor="w", padx=8, pady=2)
        self.delay_var = tk.DoubleVar(value=4.0)
        ttk.Entry(ctrl_frame, textvariable=self.delay_var).pack(fill="x", padx=8, pady=4)

        ttk.Label(ctrl_frame, text="Proxy (optional):").pack(anchor="w", padx=8, pady=2)
        self.proxy_var = tk.StringVar(value="")
        ttk.Entry(ctrl_frame, textvariable=self.proxy_var).pack(fill="x", padx=8, pady=4)

        self.countdown_var = tk.StringVar(value="Countdown: 0s")
        ttk.Label(ctrl_frame, textvariable=self.countdown_var, style="Header.TLabel").pack(anchor="w", padx=8, pady=6)

        btns = tk.Frame(ctrl_frame, bg="#131322")
        btns.pack(fill="x", padx=8, pady=6)
        ttk.Button(btns, text="Start", command=self.start_jobs).pack(side="left", expand=True, fill="x", padx=3)
        ttk.Button(btns, text="Pause/Resume", command=self.pause_resume).pack(side="left", expand=True, fill="x", padx=3)
        ttk.Button(btns, text="Stop", command=self.stop_jobs).pack(side="left", expand=True, fill="x", padx=3)

        # Main Area
        main = tk.Frame(self, bg="#0f0f17")
        main.pack(side="right", fill="both", expand=True)

        # Stats bar
        stats = tk.Frame(main, bg="#0f0f17")
        stats.pack(fill="x", padx=10, pady=6)
        self.user_info_var = tk.StringVar(value="User: - | Coin: - | IP: -")
        ttk.Label(stats, textvariable=self.user_info_var, style="Header.TLabel").pack(side="left")

        self.stat_var = tk.StringVar(value="Success jobs: 0 | Total earned: 0")
        ttk.Label(stats, textvariable=self.stat_var).pack(side="right")

        # Accounts Tree
        table_frame = ttk.LabelFrame(main, text="Instagram accounts", style="Section.TLabelframe")
        table_frame.pack(fill="both", expand=True, padx=10, pady=6)

        self.tree = ttk.Treeview(table_frame, columns=("id", "username", "instagram_username", "status"), show="headings")
        self.tree.heading("id", text="ID")
        self.tree.heading("username", text="User")
        self.tree.heading("instagram_username", text="Instagram")
        self.tree.heading("status", text="Status")
        self.tree.column("id", width=80)
        self.tree.column("username", width=180)
        self.tree.column("instagram_username", width=200)
        self.tree.column("status", width=120)
        self.tree.pack(fill="both", expand=True, padx=8, pady=8)

        self.tree.bind("<<TreeviewSelect>>", self.on_select_account)

        # Cookie tools
        cookie_frame = ttk.LabelFrame(main, text="Cookie manager", style="Section.TLabelframe")
        cookie_frame.pack(fill="x", padx=10, pady=6)
        self.cookie_shown_var = tk.StringVar(value="Cookie: not set")
        ttk.Label(cookie_frame, textvariable=self.cookie_shown_var).pack(anchor="w", padx=8, pady=4)
        ttk.Button(cookie_frame, text="Load cookie from file", command=self.load_cookie_file).pack(side="left", padx=8, pady=6)
        ttk.Button(cookie_frame, text="Set cookie manually", command=self.set_cookie_manual).pack(side="left", padx=8, pady=6)
        ttk.Button(cookie_frame, text="Open Instagram", command=lambda: webbrowser.open("https://www.instagram.com")).pack(side="left", padx=8, pady=6)

        # Log area
        log_frame = ttk.LabelFrame(main, text="Logs", style="Section.TLabelframe")
        log_frame.pack(fill="both", expand=True, padx=10, pady=6)

        self.log_text = tk.Text(log_frame, bg="#0e121b", fg="#e5e5e5", height=10, wrap="word")
        self.log_text.pack(fill="both", expand=True, padx=8, pady=8)

    # ---------------------------
    # Data init
    # ---------------------------

    def _init_data(self):
        # reload API with proxy optionally
        px = self.proxy_var.get().strip() or None
        self.api = ApiClient(auth=self.api.auth, proxy=px)

        me = self.api.me()
        if me and me.get("status") == 200 and "data" in me:
            username = me["data"]["username"]
            coin = me["data"]["coin"]
            ip = self.api.get_ip()
            self.user_info_var.set(f"User: {username} | Coin: {coin} | IP: {ip}")
            self.log(f"Đăng nhập thành công: {username}")
            self._load_accounts()
        else:
            self.user_info_var.set("User: - | Coin: - | IP: -")
            self.log("Đăng nhập thất bại. Vui lòng nhập Authorization và Save & Reload.")

    def _load_accounts(self):
        res = self.api.list_instagram_accounts()
        self.tree.delete(*self.tree.get_children())
        self.accounts = []
        if res and 'data' in res:
            for i, acc in enumerate(res['data'], start=1):
                ig_user = acc.get('instagram_username', '')
                uname = acc.get('username', '')
                acc_id = acc.get('id', 0)
                self.accounts.append(acc)
                status = "Hoạt động"
                self.tree.insert("", "end", values=(acc_id, uname, ig_user, status))
            self.log(f"Đã tải {len(self.accounts)} tài khoản Instagram.")
        else:
            self.log("Không thể tải danh sách tài khoản Instagram.")

    # ---------------------------
    # Actions
    # ---------------------------

    def save_and_reload_auth(self):
        auth = self.auth_entry.get().strip()
        if not auth:
            messagebox.showwarning("Warning", "Authorization không được để trống.")
            return
        if not safe_write(AUTH_FILE, auth):
            messagebox.showerror("Error", "Không thể lưu Authorization.")
            return
        self.api.auth = auth
        self._init_data()

    def clear_auth(self):
        try:
            if os.path.isfile(AUTH_FILE):
                os.remove(AUTH_FILE)
            self.auth_entry.delete(0, tk.END)
            self.api.auth = ""
            self._init_data()
            self.log("Đã xóa Authorization hiện tại.")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def on_select_account(self, event):
        sel = self.tree.selection()
        if not sel:
            return
        item = self.tree.item(sel[0])
        acc_id = item['values'][0]
        self.selected_account_id = int(acc_id)
        ck = self._read_cookie_for(self.selected_account_id)
        self.cookie_map[self.selected_account_id] = ck
        shown = (ck[:60] + "...") if ck else "not set"
        self.cookie_shown_var.set(f"Cookie: {shown}")

    def _cookie_path(self, acc_id):
        return f"{COOKIE_PREFIX}{acc_id}.txt"

    def _read_cookie_for(self, acc_id):
        return safe_read(self._cookie_path(acc_id))

    def _write_cookie_for(self, acc_id, cookie):
        return safe_write(self._cookie_path(acc_id), cookie)

    def load_cookie_file(self):
        if not self.selected_account_id:
            messagebox.showinfo("Info", "Hãy chọn tài khoản Instagram trước.")
            return
        f = filedialog.askopenfilename(title="Chọn file cookie", filetypes=[("Text files", "*.txt"), ("All files", "*.*")])
        if not f:
            return
        cookie = safe_read(f)
        if not cookie:
            messagebox.showerror("Error", "File cookie rỗng.")
            return
        if self._write_cookie_for(self.selected_account_id, cookie):
            self.cookie_map[self.selected_account_id] = cookie
            self.cookie_shown_var.set(f"Cookie: {(cookie[:60]+'...')}")
            self.log("Đã cập nhật cookie từ file.")

    def set_cookie_manual(self):
        if not self.selected_account_id:
            messagebox.showinfo("Info", "Hãy chọn tài khoản Instagram trước.")
            return
        top = tk.Toplevel(self)
        top.title("Nhập cookie Instagram")
        top.geometry("600x200")
        tk.Label(top, text="Dán cookie (chứa csrftoken=...;)", bg="#141824", fg="#e5e5e5").pack(pady=8)
        txt = tk.Text(top, height=6, bg="#0e121b", fg="#e5e5e5")
        txt.pack(fill="both", expand=True, padx=8, pady=6)

        def apply():
            cookie = txt.get("1.0", "end").strip()
            if not cookie:
                messagebox.showwarning("Warning", "Cookie không được để trống.")
                return
            if self._write_cookie_for(self.selected_account_id, cookie):
                self.cookie_map[self.selected_account_id] = cookie
                self.cookie_shown_var.set(f"Cookie: {(cookie[:60]+'...')}")
                self.log("Đã lưu cookie.")
                top.destroy()
        ttk.Button(top, text="Lưu", command=apply).pack(pady=6)

    def start_jobs(self):
        if self.job_runner and self.job_runner.is_alive():
            messagebox.showinfo("Info", "Job đang chạy.")
            return
        if not self.selected_account_id:
            messagebox.showwarning("Warning", "Chưa chọn tài khoản Instagram.")
            return

        count = self.count_var.get()
        delay = max(0.5, float(self.delay_var.get()))
        mode = self.mode_var.get()

        cookie = self.cookie_map.get(self.selected_account_id) or self._read_cookie_for(self.selected_account_id)
        if not cookie or "csrftoken=" not in cookie:
            messagebox.showerror("Error", "Cookie thiếu csrftoken hoặc chưa được set.")
            return

        # Reload API with proxy setting
        px = self.proxy_var.get().strip() or None
        self.api = ApiClient(auth=self.api.auth, proxy=px)

        # Reset stats
        self.update_stats(0, 0)

        self.job_runner = JobRunner(self, self.api, self.selected_account_id, mode, count, jitter_delay(delay), cookie)
        self.job_runner.start()
        self.log(f"Starting jobs: mode={mode}, count={count}, delay≈{delay:.2}s")

    def pause_resume(self):
        if self.job_runner and self.job_runner.is_alive():
            self.job_runner.toggle_pause()
            self.log("Toggled pause/resume.")
        else:
            self.log("Không có job đang chạy.")

    def stop_jobs(self):
        if self.job_runner and self.job_runner.is_alive():
            self.job_runner.stop()
            self.log("Đã yêu cầu dừng job.")
        else:
            self.log("Không có job đang chạy.")

    def on_cookie_die(self, account_id):
        # Remove cookie file to force re-entry as original script
        try:
            os.remove(self._cookie_path(account_id))
        except:
            pass
        messagebox.showwarning("Cookie", "Cookie đã hết hạn. Vui lòng nhập lại cookie Instagram.")

    # ---------------------------
    # UI helpers
    # ---------------------------

    def log(self, msg):
        self.log_text.insert("end", msg + "\n")
        self.log_text.see("end")

    def set_countdown(self, s):
        self.countdown_var.set(f"Countdown: {s}s")

    def update_stats(self, success_jobs, total_earned):
        self.stat_var.set(f"Success jobs: {success_jobs} | Total earned: {total_earned}")

# ---------------------------
# Main
# ---------------------------

if __name__ == "__main__":
    try:
        app = App()
        app.mainloop()
    except Exception as e:
        print("Fatal error:", e)
        print(traceback.format_exc())
