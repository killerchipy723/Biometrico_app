import customtkinter as ctk
from tkinter import filedialog, messagebox
from datetime import datetime, date
import calendar
import db
import processor
import os

ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")


class DatePickerPopup(ctk.CTkToplevel):
    """Calendario emergente ligero en CustomTkinter para seleccionar fechas sin tipear."""

    MESES_ES = [
        "", "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
        "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"
    ]
    DIAS_CORTO = ["Lu", "Ma", "Mi", "Ju", "Vi", "Sa", "Do"]

    def __init__(self, parent, target_var: ctk.StringVar, anchor_widget=None):
        super().__init__(parent)
        self.target_var = target_var
        self.title("Seleccionar fecha")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        # Intentar tomar la fecha actual del campo si es válida
        try:
            current_dt = datetime.strptime(self.target_var.get().strip(), "%Y-%m-%d").date()
        except ValueError:
            current_dt = date.today()

        self.selected_date = current_dt
        self.view_year = current_dt.year
        self.view_month = current_dt.month

        width, height = 310, 325
        self.update_idletasks()
        if anchor_widget is not None and anchor_widget.winfo_exists():
            x = anchor_widget.winfo_rootx()
            y = anchor_widget.winfo_rooty() + anchor_widget.winfo_height() + 6
        else:
            x = parent.winfo_rootx() + (parent.winfo_width() // 2) - (width // 2)
            y = parent.winfo_rooty() + (parent.winfo_height() // 2) - (height // 2)

        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        x = max(10, min(x, screen_w - width - 10))
        y = max(10, min(y, screen_h - height - 10))
        self.geometry(f"{width}x{height}+{x}+{y}")

        self._build_ui()
        self._render_calendar()

    def _build_ui(self):
        container = ctk.CTkFrame(self, corner_radius=12)
        container.pack(fill="both", expand=True, padx=10, pady=10)

        # Cabecera mes/año
        header = ctk.CTkFrame(container, fg_color="transparent")
        header.pack(fill="x", padx=6, pady=(6, 8))

        btn_prev_year = ctk.CTkButton(header, text="«", width=32, height=28, command=self._prev_year)
        btn_prev_year.pack(side="left", padx=2)

        btn_prev_month = ctk.CTkButton(header, text="‹", width=32, height=28, command=self._prev_month)
        btn_prev_month.pack(side="left", padx=2)

        self.lbl_month_year = ctk.CTkLabel(
            header, text="", font=ctk.CTkFont(size=13, weight="bold")
        )
        self.lbl_month_year.pack(side="left", expand=True)

        btn_next_month = ctk.CTkButton(header, text="›", width=32, height=28, command=self._next_month)
        btn_next_month.pack(side="right", padx=2)

        btn_next_year = ctk.CTkButton(header, text="»", width=32, height=28, command=self._next_year)
        btn_next_year.pack(side="right", padx=2)

        # Días de la semana
        days_header = ctk.CTkFrame(container, fg_color="transparent")
        days_header.pack(fill="x", padx=6)
        for idx, d_name in enumerate(self.DIAS_CORTO):
            lbl = ctk.CTkLabel(
                days_header, text=d_name, width=36,
                font=ctk.CTkFont(size=11, weight="bold"),
                text_color="#5DADE2" if idx >= 5 else ("gray30", "gray75")
            )
            lbl.grid(row=0, column=idx, padx=1, pady=2)

        # Grilla de días
        self.grid_frame = ctk.CTkFrame(container, fg_color="transparent")
        self.grid_frame.pack(fill="both", expand=True, padx=6, pady=4)

        # Pie con botón "Hoy"
        footer = ctk.CTkFrame(container, fg_color="transparent")
        footer.pack(fill="x", padx=8, pady=(4, 6))

        btn_today = ctk.CTkButton(
            footer, text="📅 Hoy", height=28, fg_color="#34495E", hover_color="#2C3E50",
            command=self._select_today
        )
        btn_today.pack(side="left")

        btn_cancel = ctk.CTkButton(
            footer, text="Cerrar", width=75, height=28, fg_color="transparent",
            border_width=1, text_color=("gray20", "gray80"), command=self.destroy
        )
        btn_cancel.pack(side="right")

    def _render_calendar(self):
        for widget in self.grid_frame.winfo_children():
            widget.destroy()

        self.lbl_month_year.configure(text=f"{self.MESES_ES[self.view_month]} {self.view_year}")
        cal = calendar.Calendar(firstweekday=0)
        month_days = cal.monthdayscalendar(self.view_year, self.view_month)
        today = date.today()

        for r_idx, week in enumerate(month_days):
            for c_idx, day_num in enumerate(week):
                if day_num == 0:
                    spacer = ctk.CTkLabel(self.grid_frame, text="", width=36, height=30)
                    spacer.grid(row=r_idx, column=c_idx, padx=1, pady=1)
                    continue

                this_date = date(self.view_year, self.view_month, day_num)
                is_selected = (this_date == self.selected_date)
                is_today = (this_date == today)

                fg = "#1F618D" if is_selected else ("#2E86C1" if is_today else ("#EBF5FB", "#2B2B2B"))
                hover = "#154360" if is_selected else ("#D6EAF8", "#3A3A3A")
                txt_color = "#FFFFFF" if (is_selected or is_today) else ("#111111", "#EAEAEA")

                btn = ctk.CTkButton(
                    self.grid_frame,
                    text=str(day_num),
                    width=36,
                    height=30,
                    corner_radius=6,
                    fg_color=fg,
                    hover_color=hover,
                    text_color=txt_color,
                    font=ctk.CTkFont(size=12, weight="bold" if (is_selected or is_today) else "normal"),
                    command=lambda d=this_date: self._pick_date(d)
                )
                btn.grid(row=r_idx, column=c_idx, padx=1, pady=1)

    def _pick_date(self, d: date):
        self.selected_date = d
        self.target_var.set(d.strftime("%Y-%m-%d"))
        self.destroy()

    def _select_today(self):
        self._pick_date(date.today())

    def _prev_month(self):
        if self.view_month == 1:
            self.view_month = 12
            self.view_year -= 1
        else:
            self.view_month -= 1
        self._render_calendar()

    def _next_month(self):
        if self.view_month == 12:
            self.view_month = 1
            self.view_year += 1
        else:
            self.view_month += 1
        self._render_calendar()

    def _prev_year(self):
        self.view_year -= 1
        self._render_calendar()

    def _next_year(self):
        self.view_year += 1
        self._render_calendar()


class BiometricApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        db.init_db()

        self.title("Sistema de Asistencias - Municipalidad de Río Piedras")

        # 1. Configuración de responsividad y tamaño mínimo
        self.resizable(True, True)
        self.minsize(820, 540)

        # 2. Definir dimensiones predeterminadas y centrar en pantalla
        app_width = 880
        app_height = 580
        self.center_window(app_width, app_height)

        self.show_login_frame()

    def center_window(self, width, height):
        """Calcula la posición para centrar la ventana en cualquier monitor."""
        self.update_idletasks()
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()

        x = (screen_width // 2) - (width // 2)
        y = (screen_height // 2) - (height // 2)

        self.geometry(f"{width}x{height}+{x}+{y}")

    def clear_window(self):
        for widget in self.winfo_children():
            widget.destroy()

    # --- VENTANA DE LOGIN PROFESIONAL ---
    def show_login_frame(self):
        self.clear_window()

        bg_frame = ctk.CTkFrame(self, fg_color="transparent")
        bg_frame.pack(fill="both", expand=True)

        login_frame = ctk.CTkFrame(
            bg_frame,
            width=430,
            height=410,
            corner_radius=18,
            border_width=1,
            border_color=("gray80", "gray25")
        )
        login_frame.place(relx=0.5, rely=0.5, anchor="center")
        login_frame.pack_propagate(False)

        badge = ctk.CTkLabel(
            login_frame,
            text="🏛️ MUNICIPALIDAD DE RÍO PIEDRAS",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=("#1F618D", "#5DADE2")
        )
        badge.pack(pady=(28, 4))

        title = ctk.CTkLabel(
            login_frame,
            text="🔐 Control de Asistencias",
            font=ctk.CTkFont(size=23, weight="bold")
        )
        title.pack(pady=(0, 4))

        subtitle = ctk.CTkLabel(
            login_frame,
            text="Inicie sesión para gestionar reportes biométricos",
            font=ctk.CTkFont(size=12),
            text_color="gray"
        )
        subtitle.pack(pady=(0, 20))

        # Campo Usuario con ícono
        user_box = ctk.CTkFrame(login_frame, fg_color="transparent", width=320)
        user_box.pack(pady=6)

        ctk.CTkLabel(user_box, text="👤", font=ctk.CTkFont(size=16), width=28).pack(side="left", padx=(0, 4))
        self.user_entry = ctk.CTkEntry(
            user_box,
            placeholder_text="Nombre de usuario",
            width=285,
            height=40,
            corner_radius=10,
            font=ctk.CTkFont(size=13)
        )
        self.user_entry.pack(side="left")
        self.user_entry.bind("<Return>", lambda event: self.pass_entry.focus())

        # Campo Contraseña con ícono y botón ver/ocultar
        pass_box = ctk.CTkFrame(login_frame, fg_color="transparent", width=320)
        pass_box.pack(pady=8)

        ctk.CTkLabel(pass_box, text="🔑", font=ctk.CTkFont(size=16), width=28).pack(side="left", padx=(0, 4))
        self.pass_entry = ctk.CTkEntry(
            pass_box,
            placeholder_text="Contraseña",
            show="•",
            width=242,
            height=40,
            corner_radius=10,
            font=ctk.CTkFont(size=13)
        )
        self.pass_entry.pack(side="left")
        self.pass_entry.bind("<Return>", lambda event: self.handle_login())

        self._pass_visible = False
        self.btn_toggle_pass = ctk.CTkButton(
            pass_box,
            text="👁",
            width=38,
            height=40,
            corner_radius=10,
            fg_color=("gray85", "gray25"),
            hover_color=("gray75", "gray35"),
            text_color=("gray15", "gray90"),
            command=self._toggle_password_visibility
        )
        self.btn_toggle_pass.pack(side="left", padx=(5, 0))

        btn_login = ctk.CTkButton(
            login_frame,
            text="🚀 Ingresar al Sistema",
            width=318,
            height=42,
            corner_radius=10,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#1F618D",
            hover_color="#154360",
            command=self.handle_login
        )
        btn_login.pack(pady=(20, 8))

        hint = ctk.CTkLabel(
            login_frame,
            text="Presione Enter para ingresar",
            font=ctk.CTkFont(size=11),
            text_color="gray"
        )
        hint.pack()

        self.after(100, self.user_entry.focus)

    def _toggle_password_visibility(self):
        self._pass_visible = not self._pass_visible
        self.pass_entry.configure(show="" if self._pass_visible else "•")
        self.btn_toggle_pass.configure(text="🙈" if self._pass_visible else "👁")

    def handle_login(self):
        user = self.user_entry.get().strip()
        password = self.pass_entry.get()
        if not user or not password:
            messagebox.showwarning("Campos incompletos", "Por favor ingrese usuario y contraseña.")
            return

        if db.verify_user(user, password):
            self.show_main_menu()
        else:
            messagebox.showerror("Error de acceso", "Usuario o contraseña incorrectos.")
            self.pass_entry.delete(0, "end")
            self.pass_entry.focus()

    # --- MENÚ PRINCIPAL ---
    def show_main_menu(self):
        self.clear_window()

        sidebar = ctk.CTkFrame(self, width=230, corner_radius=0)
        sidebar.pack(side="left", fill="y")

        lbl_title = ctk.CTkLabel(
            sidebar,
            text="🏛️ Muni Río Piedras",
            font=ctk.CTkFont(size=17, weight="bold")
        )
        lbl_title.pack(pady=(30, 4))

        lbl_sub = ctk.CTkLabel(
            sidebar,
            text="Gestión Biométrica",
            font=ctk.CTkFont(size=11),
            text_color="gray"
        )
        lbl_sub.pack(pady=(0, 24))

        btn_importar = ctk.CTkButton(
            sidebar, text="📂 Importar Reloj", height=38, corner_radius=8,
            command=self.frame_importar_view
        )
        btn_importar.pack(pady=8, padx=20, fill="x")

        btn_historial = ctk.CTkButton(
            sidebar, text="📊 Historial", height=38, corner_radius=8,
            command=self.frame_historial_view
        )
        btn_historial.pack(pady=8, padx=20, fill="x")

        btn_salir = ctk.CTkButton(
            sidebar, text="🚪 Cerrar Sesión", height=38, corner_radius=8,
            fg_color="#C0392B", hover_color="#962D22",
            command=self.show_login_frame
        )
        btn_salir.pack(side="bottom", pady=20, padx=20, fill="x")

        self.content_area = ctk.CTkFrame(self, fg_color="transparent")
        self.content_area.pack(side="right", expand=True, fill="both", padx=20, pady=20)

        self.frame_importar_view()

    # --- VISTA: IMPORTAR ARCHIVO ---
    def frame_importar_view(self):
        for widget in self.content_area.winfo_children():
            widget.destroy()

        card = ctk.CTkFrame(
            self.content_area,
            corner_radius=16,
            border_width=1,
            border_color=("gray82", "gray25")
        )
        card.place(relx=0.5, rely=0.5, anchor="center")

        lbl = ctk.CTkLabel(
            card,
            text="📄 Generar Planilla de Asistencias",
            font=ctk.CTkFont(size=20, weight="bold")
        )
        lbl.pack(pady=(24, 6), padx=36)

        lbl_desc = ctk.CTkLabel(
            card,
            text="Seleccione el archivo TXT y elija el rango de fechas desde el calendario",
            font=ctk.CTkFont(size=12),
            text_color="gray"
        )
        lbl_desc.pack(pady=(0, 18), padx=36)

        self.file_path_var = ctk.StringVar(value="Ningún archivo seleccionado...")

        btn_file = ctk.CTkButton(
            card,
            text="📂 Seleccionar TXT del Biométrico",
            width=280,
            height=38,
            corner_radius=10,
            command=self.select_file
        )
        btn_file.pack(pady=4)

        lbl_file = ctk.CTkLabel(
            card,
            textvariable=self.file_path_var,
            text_color="gray",
            font=ctk.CTkFont(size=11),
            wraplength=360
        )
        lbl_file.pack(pady=(2, 16), padx=24)

        # Selector tipo fecha (sin escritura manual obligatoria)
        frame_fechas = ctk.CTkFrame(card, fg_color="transparent")
        frame_fechas.pack(pady=6, padx=28)

        hoy_str = date.today().strftime("%Y-%m-%d")
        self.var_desde = ctk.StringVar(value=hoy_str)
        self.var_hasta = ctk.StringVar(value=hoy_str)

        # Fecha Desde
        ctk.CTkLabel(
            frame_fechas, text="🗓️ Fecha Desde:", font=ctk.CTkFont(size=13, weight="bold")
        ).grid(row=0, column=0, sticky="e", padx=(0, 10), pady=8)

        entry_desde = ctk.CTkEntry(
            frame_fechas, textvariable=self.var_desde, width=135, height=35,
            state="readonly", justify="center", font=ctk.CTkFont(size=12)
        )
        entry_desde.grid(row=0, column=1, padx=4, pady=8)

        btn_cal_desde = ctk.CTkButton(
            frame_fechas, text="📅 Elegir", width=85, height=35,
            fg_color="#2E86C1", hover_color="#21618C",
            command=lambda w=entry_desde: DatePickerPopup(self, self.var_desde, w)
        )
        btn_cal_desde.grid(row=0, column=2, padx=(4, 0), pady=8)

        # Fecha Hasta
        ctk.CTkLabel(
            frame_fechas, text="🗓️ Fecha Hasta:", font=ctk.CTkFont(size=13, weight="bold")
        ).grid(row=1, column=0, sticky="e", padx=(0, 10), pady=8)

        entry_hasta = ctk.CTkEntry(
            frame_fechas, textvariable=self.var_hasta, width=135, height=35,
            state="readonly", justify="center", font=ctk.CTkFont(size=12)
        )
        entry_hasta.grid(row=1, column=1, padx=4, pady=8)

        btn_cal_hasta = ctk.CTkButton(
            frame_fechas, text="📅 Elegir", width=85, height=35,
            fg_color="#2E86C1", hover_color="#21618C",
            command=lambda w=entry_hasta: DatePickerPopup(self, self.var_hasta, w)
        )
        btn_cal_hasta.grid(row=1, column=2, padx=(4, 0), pady=8)

        btn_procesar = ctk.CTkButton(
            card,
            text="✅ Generar Excel y Abrir",
            fg_color="#27AE60",
            hover_color="#219653",
            width=280,
            height=42,
            corner_radius=10,
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self.procesar_archivo
        )
        btn_procesar.pack(pady=(20, 26))

    def select_file(self):
        file = filedialog.askopenfilename(
            filetypes=[("Archivos de texto", "*.txt"), ("Todos los archivos", "*.*")]
        )
        if file:
            self.file_path_var.set(file)

    def procesar_archivo(self):
        txt_path = self.file_path_var.get()
        if not os.path.exists(txt_path):
            messagebox.showerror("Error", "Por favor seleccione un archivo TXT válido.")
            return

        try:
            f_desde = datetime.strptime(self.var_desde.get(), "%Y-%m-%d")
            f_hasta = datetime.strptime(self.var_hasta.get(), "%Y-%m-%d")
        except ValueError:
            messagebox.showerror("Formato", "Seleccione fechas válidas desde el calendario.")
            return

        if f_desde > f_hasta:
            messagebox.showerror("Rango inválido", "La 'Fecha Desde' no puede ser mayor que la 'Fecha Hasta'.")
            return

        try:
            excel_generado = processor.procesar_biometrico(txt_path, f_desde, f_hasta)
            db.log_import(
                os.path.basename(txt_path),
                f_desde.strftime('%Y-%m-%d'),
                f_hasta.strftime('%Y-%m-%d')
            )
            messagebox.showinfo("Éxito", f"¡Planilla generada con éxito!\nGuardada en: {excel_generado}")
        except Exception as e:
            messagebox.showerror("Error de Procesamiento", f"Ocurrió un error al procesar:\n{str(e)}")

    # --- VISTA: HISTORIAL ---
    def frame_historial_view(self):
        for widget in self.content_area.winfo_children():
            widget.destroy()

        form_frame = ctk.CTkFrame(self.content_area, fg_color="transparent")
        form_frame.place(relx=0.5, rely=0.5, anchor="center")

        lbl = ctk.CTkLabel(
            form_frame, text="📊 Historial de Importaciones", font=ctk.CTkFont(size=20, weight="bold")
        )
        lbl.pack(pady=(0, 10), anchor="center")

        history_frame = ctk.CTkScrollableFrame(form_frame, width=560, height=320)
        history_frame.pack(pady=10, anchor="center")

        rows = db.get_history()

        header = ctk.CTkLabel(
            history_frame,
            text=f"{'Archivo':<22} | {'Desde':<11} | {'Hasta':<11} | {'Fecha Importación'}",
            font=ctk.CTkFont(weight="bold", family="Courier", size=11)
        )
        header.pack(anchor="w", pady=2)

        if not rows:
            lbl_empty = ctk.CTkLabel(
                history_frame, text="No hay registros de importación aún.", text_color="gray"
            )
            lbl_empty.pack(pady=20)
        else:
            for r in rows:
                txt_row = f"{r['filename']:<22} | {str(r['date_from']):<11} | {str(r['date_to']):<11} | {r['imported_at']}"
                lbl_row = ctk.CTkLabel(
                    history_frame, text=txt_row, font=ctk.CTkFont(family="Courier", size=11)
                )
                lbl_row.pack(anchor="w", pady=2)


if __name__ == "__main__":
    app = BiometricApp()
    app.mainloop()