"""
gui.py
------
Tkinter/ttk əsaslı istifadəçi interfeysi.

Orijinal versiyadan fərqli olaraq:
  * İki bölmə var: "Yeni Mesaj" və "Zamanlanmış Mesajlar" (siyahı + status).
  * Bütün girişlər `validators.py` ilə yoxlanılır və istifadəçiyə aydın xəta
    mesajları göstərilir.
  * Siyahıda hər tapşırığın statusu (Gözləyir / Göndərildi / Uğursuz / Ləğv
    edildi) görünür və istənilən "gözləyən" tapşırıq ləğv edilə bilər.
  * Siyahı avtomatik olaraq bir neçə saniyədən bir yenilənir.
"""

import logging
import tkinter as tk
from tkinter import ttk, messagebox

from .models import ScheduledMessage
from .storage import JobStorage
from .scheduler import SchedulerThread
from . import validators

logger = logging.getLogger("whatsapp_scheduler")

STATUS_LABELS = {
    "pending": "Gözləyir",
    "sent": "Göndərildi",
    "failed": "Uğursuz",
    "cancelled": "Ləğv edildi",
}

DEFAULT_COUNTRY_CODE = "+994"


class App:
    def __init__(self, root: tk.Tk, storage: JobStorage, scheduler: SchedulerThread):
        self.root = root
        self.storage = storage
        self.scheduler = scheduler

        self.root.title("WhatsApp Mesaj Zamanlayıcı")
        self.root.geometry("760x560")
        self.root.minsize(680, 480)

        self._build_style()
        self._build_layout()
        self._refresh_table()
        self._auto_refresh()

    # ---------------------------------------------------------------- style
    def _build_style(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TNotebook.Tab", padding=(16, 8))
        style.configure("Accent.TButton", font=("Segoe UI", 10, "bold"))
        style.configure("Treeview", rowheight=26)
        style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"))

    # --------------------------------------------------------------- layout
    def _build_layout(self):
        notebook = ttk.Notebook(self.root)
        notebook.pack(fill="both", expand=True, padx=10, pady=10)

        self.new_tab = ttk.Frame(notebook, padding=16)
        self.list_tab = ttk.Frame(notebook, padding=16)

        notebook.add(self.new_tab, text="  Yeni Mesaj  ")
        notebook.add(self.list_tab, text="  Zamanlanmış Mesajlar  ")

        self._build_new_tab(self.new_tab)
        self._build_list_tab(self.list_tab)

    def _build_new_tab(self, parent):
        parent.columnconfigure(1, weight=1)

        ttk.Label(parent, text="Telefon nömrəsi:").grid(row=0, column=0, sticky="w", pady=6)
        self.phone_var = tk.StringVar()
        ttk.Entry(parent, textvariable=self.phone_var).grid(row=0, column=1, sticky="ew", pady=6)
        ttk.Label(parent, text=f"(boş buraxsanız {DEFAULT_COUNTRY_CODE} əlavə olunur, məs: 501234567)",
                  foreground="#666").grid(row=1, column=1, sticky="w")

        self.is_group_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(parent, text="Bu bir qrup ID-dir (qrup dəvət linkinin sonu)",
                         variable=self.is_group_var).grid(row=2, column=1, sticky="w", pady=(0, 6))

        ttk.Label(parent, text="Mesaj:").grid(row=3, column=0, sticky="nw", pady=6)
        self.message_text = tk.Text(parent, width=40, height=6, wrap="word")
        self.message_text.grid(row=3, column=1, sticky="ew", pady=6)

        ttk.Label(parent, text="Tarix (YYYY-MM-DD):").grid(row=4, column=0, sticky="w", pady=6)
        self.date_var = tk.StringVar()
        ttk.Entry(parent, textvariable=self.date_var).grid(row=4, column=1, sticky="ew", pady=6)

        ttk.Label(parent, text="Saat (HH:MM, 24 saat formatı):").grid(row=5, column=0, sticky="w", pady=6)
        self.time_var = tk.StringVar()
        ttk.Entry(parent, textvariable=self.time_var).grid(row=5, column=1, sticky="ew", pady=6)

        btn = ttk.Button(parent, text="Mesajı Zamanla", style="Accent.TButton", command=self._on_schedule)
        btn.grid(row=6, column=1, sticky="e", pady=16)

        note = (
            "Qeyd: Göndərmə anında kompüter kilidli olmamalı, WhatsApp Web-ə "
            "əvvəlcədən daxil olunmalı və brauzer/klaviatura başqa iş üçün "
            "istifadə olunmamalıdır (avtomatlaşdırma fiziki Enter düyməsini simulyasiya edir)."
        )
        ttk.Label(parent, text=note, foreground="#666", wraplength=520, justify="left").grid(
            row=7, column=0, columnspan=2, sticky="w", pady=(10, 0)
        )

    def _build_list_tab(self, parent):
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(0, weight=1)

        columns = ("phone", "when", "status", "message")
        self.tree = ttk.Treeview(parent, columns=columns, show="headings", selectmode="browse")
        self.tree.heading("phone", text="Telefon")
        self.tree.heading("when", text="Tarix / Saat")
        self.tree.heading("status", text="Status")
        self.tree.heading("message", text="Mesaj")
        self.tree.column("phone", width=130)
        self.tree.column("when", width=140)
        self.tree.column("status", width=100)
        self.tree.column("message", width=280)
        self.tree.grid(row=0, column=0, sticky="nsew")

        scrollbar = ttk.Scrollbar(parent, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.grid(row=0, column=1, sticky="ns")

        btn_frame = ttk.Frame(parent)
        btn_frame.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        ttk.Button(btn_frame, text="Yenilə", command=self._refresh_table).pack(side="left")
        ttk.Button(btn_frame, text="Seçilmişi Ləğv Et", command=self._cancel_selected).pack(side="left", padx=8)
        ttk.Button(btn_frame, text="Seçilmişi Sil", command=self._delete_selected).pack(side="left")

    # ------------------------------------------------------------- actions
    def _on_schedule(self):
        try:
            phone = validators.normalize_phone(self.phone_var.get(), DEFAULT_COUNTRY_CODE)
            message = validators.validate_message(self.message_text.get("1.0", tk.END))
            date_str = validators.validate_date(self.date_var.get())
            time_str = validators.validate_time(self.time_var.get())
            dt_str = f"{date_str} {time_str}"
            validators.validate_future(dt_str)
        except validators.ValidationError as exc:
            messagebox.showwarning("Giriş xətası", str(exc))
            return

        job = ScheduledMessage(
            phone=phone,
            message=message,
            send_datetime=dt_str,
            is_group=self.is_group_var.get(),
        )
        self.storage.add(job)
        logger.info("Yeni tapşırıq əlavə edildi: %s", job.id)

        messagebox.showinfo(
            "Zamanlandı",
            f"Mesaj {dt_str} tarixinə/saatına zamanlandı.\nTapşırıq ID: {job.id}",
        )
        self._clear_form()
        self._refresh_table()

    def _clear_form(self):
        self.phone_var.set("")
        self.message_text.delete("1.0", tk.END)
        self.date_var.set("")
        self.time_var.set("")
        self.is_group_var.set(False)

    def _selected_job_id(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Seçim yoxdur", "Zəhmət olmasa siyahıdan bir tapşırıq seçin.")
            return None
        return sel[0]

    def _cancel_selected(self):
        job_id = self._selected_job_id()
        if not job_id:
            return
        job = self.storage.get(job_id)
        if not job:
            return
        if job.status != "pending":
            messagebox.showinfo("Mümkün deyil", "Yalnız 'Gözləyir' statusunda olan tapşırıqlar ləğv edilə bilər.")
            return
        job.status = "cancelled"
        self.storage.update(job)
        self._refresh_table()

    def _delete_selected(self):
        job_id = self._selected_job_id()
        if not job_id:
            return
        if messagebox.askyesno("Təsdiq", "Bu tapşırığı siyahıdan tamamilə silmək istəyirsiniz?"):
            self.storage.delete(job_id)
            self._refresh_table()

    # ------------------------------------------------------------- refresh
    def _refresh_table(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        jobs = sorted(self.storage.get_all(), key=lambda j: j.send_datetime)
        for job in jobs:
            preview = job.message.replace("\n", " ")
            if len(preview) > 60:
                preview = preview[:57] + "..."
            self.tree.insert(
                "", "end", iid=job.id,
                values=(job.phone, job.send_datetime, STATUS_LABELS.get(job.status, job.status), preview),
            )

    def _auto_refresh(self):
        self._refresh_table()
        self.root.after(5000, self._auto_refresh)
