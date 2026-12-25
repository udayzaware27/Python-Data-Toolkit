
import json
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path

import pandas as pd
import numpy as np

import matplotlib
matplotlib.use("TkAgg")

from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


class DataAnalyzer:

    PREVIEW_ROWS = 100

    def __init__(self, root):

        self.root = root
        self.root.title("Data Analyzer")
        self.root.geometry("1450x850")
        self.root.minsize(1050, 650)

        self.df = None
        self.report = None
        self.source_path = None

        self.text_columns = []
        self.numeric_columns = []
        self.numeric_values = {}

        self.chart_figure = None
        self.chart_canvas = None
        self.chart_widget = None
        self.hover_connection = None
        self.hover_annotation = None

        self.file_var = tk.StringVar()
        self.group_var = tk.StringVar()
        self.value_var = tk.StringVar()
        self.aggregation_var = tk.StringVar(value="sum")
        self.chart_type_var = tk.StringVar(value="Pie Chart")

        self.summary_var = tk.StringVar(
            value="Rows: — | Columns: —"
        )

        self.status_var = tk.StringVar(
            value="Select a dataset to begin."
        )

        self.setup_style()
        self.build_interface()

    # =====================================================
    # STYLE
    # =====================================================

    def setup_style(self):

        style = ttk.Style()

        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure(
            "Title.TLabel",
            font=("Arial", 19, "bold")
        )

        style.configure(
            "Treeview",
            rowheight=25,
            font=("Arial", 9)
        )

        style.configure(
            "Treeview.Heading",
            font=("Arial", 9, "bold")
        )

        style.configure(
            "Primary.TButton",
            font=("Arial", 10, "bold"),
            padding=7
        )

    # =====================================================
    # MAIN INTERFACE
    # =====================================================

    def build_interface(self):

        main = ttk.Frame(self.root, padding=12)
        main.pack(fill="both", expand=True)

        # Header
        header = ttk.Frame(main)
        header.pack(fill="x", pady=(0, 10))

        ttk.Label(
            header,
            text="Data Analyzer",
            style="Title.TLabel"
        ).pack(side="left")

        ttk.Button(
            header,
            text="Reset",
            command=self.reset_application
        ).pack(side="right")

        # Dataset section
        file_box = ttk.LabelFrame(
            main,
            text="Dataset",
            padding=10
        )
        file_box.pack(fill="x", pady=(0, 10))

        file_box.columnconfigure(1, weight=1)

        ttk.Label(
            file_box,
            text="File:"
        ).grid(row=0, column=0, padx=5)

        ttk.Entry(
            file_box,
            textvariable=self.file_var,
            state="readonly"
        ).grid(
            row=0,
            column=1,
            sticky="ew",
            padx=5
        )

        ttk.Button(
            file_box,
            text="Browse",
            command=self.browse_file
        ).grid(row=0, column=2, padx=5)

        ttk.Button(
            file_box,
            text="Load Dataset",
            style="Primary.TButton",
            command=self.load_dataset
        ).grid(row=0, column=3, padx=5)

        ttk.Label(
            file_box,
            textvariable=self.summary_var
        ).grid(
            row=1,
            column=0,
            columnspan=4,
            sticky="w",
            padx=5,
            pady=(10, 0)
        )

        # Analysis configuration
        config = ttk.LabelFrame(
            main,
            text="Analysis Configuration",
            padding=10
        )
        config.pack(fill="x", pady=(0, 10))

        ttk.Label(
            config,
            text="Group By:"
        ).grid(row=0, column=0, padx=5)

        self.group_combo = ttk.Combobox(
            config,
            textvariable=self.group_var,
            state="readonly",
            width=19
        )
        self.group_combo.grid(row=0, column=1, padx=5)

        ttk.Label(
            config,
            text="Aggregation:"
        ).grid(row=0, column=2, padx=5)

        self.aggregation_combo = ttk.Combobox(
            config,
            textvariable=self.aggregation_var,
            state="readonly",
            width=12,
            values=[
                "sum",
                "mean",
                "median",
                "count",
                "min",
                "max"
            ]
        )
        self.aggregation_combo.grid(
            row=0,
            column=3,
            padx=5
        )

        ttk.Label(
            config,
            text="Value Column:"
        ).grid(row=0, column=4, padx=5)

        self.value_combo = ttk.Combobox(
            config,
            textvariable=self.value_var,
            state="readonly",
            width=22
        )
        self.value_combo.grid(
            row=0,
            column=5,
            padx=5
        )

        ttk.Button(
            config,
            text="Generate Report",
            style="Primary.TButton",
            command=self.generate_report
        ).grid(row=0, column=6, padx=8)

        # Visualization controls
        visual = ttk.LabelFrame(
            main,
            text="Visualization",
            padding=10
        )
        visual.pack(fill="x", pady=(0, 10))

        ttk.Label(
            visual,
            text="Chart Type:"
        ).pack(side="left", padx=5)

        ttk.Combobox(
            visual,
            textvariable=self.chart_type_var,
            state="readonly",
            width=17,
            values=[
                "Bar Chart",
                "Column Chart",
                "Line Chart",
                "Pie Chart"
            ]
        ).pack(side="left", padx=5)

        ttk.Button(
            visual,
            text="Generate Chart",
            command=self.generate_chart
        ).pack(side="left", padx=5)

        ttk.Button(
            visual,
            text="Export Report",
            command=self.export_report
        ).pack(side="left", padx=5)

        ttk.Button(
            visual,
            text="Export Chart",
            command=self.export_chart
        ).pack(side="left", padx=5)

        # =================================================
        # SIDE-BY-SIDE PREVIEW
        # =================================================

        self.preview = ttk.Panedwindow(
            main,
            orient="horizontal"
        )

        self.preview.pack(
            fill="both",
            expand=True,
            pady=5
        )

        self.table_frame = ttk.LabelFrame(
            self.preview,
            text="Report Preview",
            padding=5
        )

        self.chart_frame = ttk.LabelFrame(
            self.preview,
            text="Chart Preview",
            padding=5
        )

        self.preview.add(
            self.table_frame,
            weight=1
        )

        self.preview.add(
            self.chart_frame,
            weight=1
        )

        self.build_table()
        self.build_chart_area()

        self.root.after(
            300,
            self.set_initial_split
        )

        # Footer
        footer = ttk.Frame(main)
        footer.pack(fill="x", pady=(5, 0))

        ttk.Label(
            footer,
            textvariable=self.status_var
        ).pack(side="left")

    def set_initial_split(self):

        try:

            width = self.preview.winfo_width()

            if width > 200:
                self.preview.sashpos(
                    0,
                    width // 2
                )

        except tk.TclError:
            pass

    # =====================================================
    # REPORT TABLE
    # =====================================================

    def build_table(self):

        self.table = ttk.Treeview(
            self.table_frame,
            show="headings"
        )

        vertical = ttk.Scrollbar(
            self.table_frame,
            orient="vertical",
            command=self.table.yview
        )

        horizontal = ttk.Scrollbar(
            self.table_frame,
            orient="horizontal",
            command=self.table.xview
        )

        self.table.configure(
            yscrollcommand=vertical.set,
            xscrollcommand=horizontal.set
        )

        self.table.grid(
            row=0,
            column=0,
            sticky="nsew"
        )

        vertical.grid(
            row=0,
            column=1,
            sticky="ns"
        )

        horizontal.grid(
            row=1,
            column=0,
            sticky="ew"
        )

        self.table_frame.rowconfigure(
            0,
            weight=1
        )

        self.table_frame.columnconfigure(
            0,
            weight=1
        )

    def display_table(self, dataframe):

        self.clear_table()

        columns = list(dataframe.columns)

        self.table["columns"] = columns

        for column in columns:

            self.table.heading(
                column,
                text=str(column)
            )

            self.table.column(
                column,
                width=150,
                minwidth=90,
                stretch=True
            )

        for row in dataframe.head(
            self.PREVIEW_ROWS
        ).itertuples(index=False, name=None):

            self.table.insert(
                "",
                "end",
                values=[
                    self.format_value(value)
                    for value in row
                ]
            )

    @staticmethod
    def format_value(value):

        if pd.isna(value):
            return ""

        if isinstance(value, (float, np.floating)):
            return f"{value:,.2f}"

        return str(value)

    # =====================================================
    # SCROLLABLE CHART AREA
    # =====================================================

    def build_chart_area(self):

        self.chart_area = tk.Canvas(
            self.chart_frame,
            highlightthickness=0,
            background="white"
        )

        self.chart_vertical = ttk.Scrollbar(
            self.chart_frame,
            orient="vertical",
            command=self.chart_area.yview
        )

        self.chart_horizontal = ttk.Scrollbar(
            self.chart_frame,
            orient="horizontal",
            command=self.chart_area.xview
        )

        self.chart_area.configure(
            yscrollcommand=self.chart_vertical.set,
            xscrollcommand=self.chart_horizontal.set
        )

        self.chart_area.grid(
            row=0,
            column=0,
            sticky="nsew"
        )

        self.chart_vertical.grid(
            row=0,
            column=1,
            sticky="ns"
        )

        self.chart_horizontal.grid(
            row=1,
            column=0,
            sticky="ew"
        )

        self.chart_frame.rowconfigure(
            0,
            weight=1
        )

        self.chart_frame.columnconfigure(
            0,
            weight=1
        )

        self.chart_inner = ttk.Frame(
            self.chart_area
        )

        self.chart_window = self.chart_area.create_window(
            (0, 0),
            window=self.chart_inner,
            anchor="nw"
        )

        self.chart_inner.bind(
            "<Configure>",
            self.update_chart_scrollregion
        )



    def update_chart_scrollregion(self, event=None):

        self.chart_area.configure(
            scrollregion=self.chart_area.bbox("all")
        )

    # =====================================================
    # DATASET LOADING
    # =====================================================

    def browse_file(self):

        filename = filedialog.askopenfilename(
            title="Select Dataset",
            filetypes=[
                (
                    "Supported Files",
                    "*.csv *.xlsx *.xls *.xlsm *.json *.jsonl"
                ),
                ("CSV Files", "*.csv"),
                ("Excel Files", "*.xlsx *.xls *.xlsm"),
                ("JSON Files", "*.json"),
                ("JSONL Files", "*.jsonl"),
                ("All Files", "*.*")
            ]
        )

        if filename:

            self.source_path = Path(filename)
            self.file_var.set(filename)

            self.status_var.set(
                "File selected. Click Load Dataset."
            )

    def read_file(self, path):

        suffix = path.suffix.lower()

        if suffix == ".csv":

            return pd.read_csv(
                path,
                low_memory=False
            )

        if suffix in {".xlsx", ".xls", ".xlsm"}:

            return pd.read_excel(path)

        if suffix == ".jsonl":

            return pd.read_json(
                path,
                lines=True
            )

        if suffix == ".json":

            try:

                return pd.read_json(path)

            except ValueError:

                with open(
                    path,
                    "r",
                    encoding="utf-8-sig"
                ) as file:

                    data = json.load(file)

                if isinstance(data, list):
                    return pd.json_normalize(data)

                if isinstance(data, dict):
                    return pd.json_normalize(data)

                raise ValueError(
                    "Unsupported JSON structure."
                )

        raise ValueError(
            "Unsupported file format."
        )

    def load_dataset(self):

        if not self.source_path:

            messagebox.showwarning(
                "Dataset Required",
                "Select a dataset first."
            )
            return

        self.root.configure(cursor="watch")

        self.status_var.set(
            "Loading dataset..."
        )

        path = self.source_path

        def worker():

            try:

                data = self.read_file(path)

                self.root.after(
                    0,
                    lambda: self.load_success(data)
                )

            except Exception as error:

                self.root.after(
                    0,
                    lambda msg=str(error): self.load_error(msg)
                )

        threading.Thread(
            target=worker,
            daemon=True
        ).start()

    def load_success(self, data):

        self.root.configure(cursor="")

        self.df = data
        self.report = None

        self.summary_var.set(
            f"Rows: {len(data):,} | "
            f"Columns: {len(data.columns):,}"
        )

        self.detect_columns()

        self.group_combo["values"] = self.text_columns
        self.value_combo["values"] = self.numeric_columns

        self.group_var.set(
            self.text_columns[0]
            if self.text_columns else ""
        )

        self.value_var.set(
            self.numeric_columns[0]
            if self.numeric_columns else ""
        )

        self.clear_table()
        self.clear_chart()

        self.status_var.set(
            "Dataset loaded successfully."
        )

        messagebox.showinfo(
            "Dataset Loaded",
            f"Rows: {len(data):,}\n"
            f"Columns: {len(data.columns):,}\n"
            f"Text Columns: {len(self.text_columns)}\n"
            f"Numeric Columns: {len(self.numeric_columns)}"
        )

    def load_error(self, error):

        self.root.configure(cursor="")

        self.status_var.set(
            "Dataset loading failed."
        )

        messagebox.showerror(
            "Loading Error",
            error
        )

    # =====================================================
    # COLUMN DETECTION
    # =====================================================

    def detect_columns(self):

        self.text_columns = []
        self.numeric_columns = []
        self.numeric_values = {}

        for column in self.df.columns:

            series = self.df[column]

            if pd.api.types.is_numeric_dtype(series):

                self.numeric_columns.append(column)

                self.numeric_values[column] = pd.to_numeric(
                    series,
                    errors="coerce"
                )

            else:

                converted = pd.to_numeric(
                    series.astype("string")
                    .str.strip()
                    .str.replace(",", "", regex=False),
                    errors="coerce"
                )

                non_null = series.notna().sum()

                if (
                    non_null > 0
                    and converted.notna().sum() / non_null >= 0.90
                ):

                    self.numeric_columns.append(column)
                    self.numeric_values[column] = converted

                else:
                    self.text_columns.append(column)

    # =====================================================
    # REPORT GENERATION
    # =====================================================

    def generate_report(self):

        if self.df is None:

            messagebox.showwarning(
                "Dataset Required",
                "Load a dataset first."
            )
            return

        group_col = self.group_var.get()
        value_col = self.value_var.get()
        aggregation = self.aggregation_var.get()

        if not group_col:

            messagebox.showwarning(
                "Selection Required",
                "Select a Group By column."
            )
            return

        try:

            if aggregation == "count":

                result = (
                    self.df.groupby(
                        group_col,
                        dropna=False
                    )
                    .size()
                    .reset_index(name="count")
                )

                sort_col = "count"

            else:

                if not value_col:

                    messagebox.showwarning(
                        "Selection Required",
                        "Select a numeric column."
                    )
                    return

                data = pd.DataFrame({
                    group_col: self.df[group_col],
                    value_col: self.numeric_values[value_col]
                })

                result = (
                    data.groupby(
                        group_col,
                        dropna=False
                    )[value_col]
                    .agg(aggregation)
                    .reset_index()
                )

                sort_col = value_col

            result = (
                result.sort_values(
                    sort_col,
                    ascending=False,
                    na_position="last"
                )
                .reset_index(drop=True)
            )

            self.report = result

            self.display_table(result)
            self.clear_chart()

            self.status_var.set(
                f"Report generated: {len(result):,} groups. "
                f"Showing first {min(len(result), self.PREVIEW_ROWS)}."
            )

        except Exception as error:

            messagebox.showerror(
                "Report Error",
                str(error)
            )

    # =====================================================
    # CHART GENERATION
    # =====================================================

    def generate_chart(self):

        if self.report is None:

            messagebox.showwarning(
                "Report Required",
                "Generate a report first."
            )
            return

        if len(self.report.columns) < 2:

            messagebox.showwarning(
                "Chart Error",
                "Report has insufficient columns."
            )
            return

        chart_type = self.chart_type_var.get()

        category_col = self.report.columns[0]
        value_col = self.report.columns[1]

        try:

            data = self.report.copy()

            data[value_col] = pd.to_numeric(
                data[value_col],
                errors="coerce"
            )

            data = data.dropna(
                subset=[value_col]
            )

            limit = 10 if chart_type == "Pie Chart" else 15
            data = data.head(limit)

            if data.empty:
                raise ValueError(
                    "No valid numeric values available."
                )

            labels = (
                data[category_col]
                .fillna("Unknown")
                .astype(str)
            )

            values = data[value_col]

            self.clear_chart()

            # Compact dimensions for all charts.
            fig = Figure(
                figsize=(6.2, 4.1),
                dpi=90
            )

            ax = fig.add_subplot(111)

            title = f"{value_col} by {category_col}"

            # ---------------------------------------------
            # BAR CHART
            # ---------------------------------------------

            if chart_type == "Bar Chart":

                ax.barh(
                    labels.iloc[::-1],
                    values.iloc[::-1]
                )

                ax.set_title(
                    title,
                    fontsize=11,
                    pad=10
                )

                ax.set_xlabel(str(value_col), fontsize=8)
                ax.set_ylabel(str(category_col), fontsize=8)

                ax.tick_params(labelsize=8)

                ax.grid(
                    axis="x",
                    alpha=0.25
                )

            # ---------------------------------------------
            # COLUMN CHART
            # ---------------------------------------------

            elif chart_type == "Column Chart":

                ax.bar(
                    labels,
                    values
                )

                ax.set_title(
                    title,
                    fontsize=11,
                    pad=10
                )

                ax.set_xlabel(str(category_col), fontsize=8)
                ax.set_ylabel(str(value_col), fontsize=8)

                ax.tick_params(
                    axis="x",
                    rotation=35,
                    labelsize=8
                )

                ax.tick_params(
                    axis="y",
                    labelsize=8
                )

                ax.grid(
                    axis="y",
                    alpha=0.25
                )

            # ---------------------------------------------
            # LINE CHART
            # ---------------------------------------------

            elif chart_type == "Line Chart":

                ax.plot(
                    labels,
                    values,
                    marker="o",
                    markersize=4,
                    linewidth=1.7
                )

                ax.set_title(
                    title,
                    fontsize=11,
                    pad=10
                )

                ax.set_xlabel(str(category_col), fontsize=8)
                ax.set_ylabel(str(value_col), fontsize=8)

                ax.tick_params(
                    axis="x",
                    rotation=35,
                    labelsize=8
                )

                ax.tick_params(
                    axis="y",
                    labelsize=8
                )

                ax.grid(
                    axis="y",
                    alpha=0.25
                )

            # ---------------------------------------------
            # PIE CHART
            # ---------------------------------------------

            elif chart_type == "Pie Chart":

                valid = values > 0

                pie_values = values[valid]
                pie_labels = labels[valid]

                if pie_values.empty:

                    raise ValueError(
                        "Pie chart requires positive values."
                    )

                wedges, _ = ax.pie(
                    pie_values,
                    labels=None,
                    startangle=90,
                    counterclock=False,
                    wedgeprops={
                        "edgecolor": "white",
                        "linewidth": 1
                    }
                )

                ax.set_title(
                    title,
                    fontsize=11,
                    pad=10
                )

                ax.axis("equal")

                # Legend below the chart.
                ax.legend(
                    wedges,
                    pie_labels.tolist(),
                    title=str(category_col),
                    loc="upper center",
                    bbox_to_anchor=(0.5, -0.08),
                    ncol=3,
                    fontsize=7,
                    title_fontsize=8,
                    frameon=False,
                    columnspacing=1.2,
                    handlelength=1
                )

                fig.subplots_adjust(
                    left=0.08,
                    right=0.92,
                    top=0.88,
                    bottom=0.25
                )

                # Hover annotation.
                annotation = ax.annotate(
                    "",
                    xy=(0, 0),
                    xytext=(0, 0),
                    textcoords="offset points",
                    ha="center",
                    va="center",
                    fontsize=9,
                    fontweight="bold",
                    bbox={
                        "boxstyle": "round,pad=0.4",
                        "fc": "white",
                        "ec": "#555555",
                        "alpha": 0.95
                    }
                )

                annotation.set_visible(False)

                total = float(pie_values.sum())

                def on_hover(event):

                    if event.inaxes != ax:

                        if annotation.get_visible():
                            annotation.set_visible(False)
                            self.chart_canvas.draw_idle()

                        return

                    found = False

                    for wedge, label, value in zip(
                        wedges,
                        pie_labels,
                        pie_values
                    ):

                        contains, _ = wedge.contains(event)

                        if contains:

                            percentage = (
                                float(value) / total
                            ) * 100

                            annotation.xy = (
                                event.xdata,
                                event.ydata
                            )

                            annotation.set_text(
                                f"{label}\n{percentage:.2f}%"
                            )

                            annotation.set_visible(True)

                            found = True
                            break

                    if not found:
                        annotation.set_visible(False)

                    self.chart_canvas.draw_idle()

                self._pie_hover_callback = on_hover

            # ---------------------------------------------
            # FIGURE LAYOUT
            # ---------------------------------------------

            else:

                raise ValueError(
                    "Unsupported chart type."
                )

            if chart_type != "Pie Chart":
                fig.tight_layout()

            self.chart_figure = fig

            # Embed chart.
            self.chart_canvas = FigureCanvasTkAgg(
                fig,
                master=self.chart_inner
            )

            self.chart_widget = (
                self.chart_canvas.get_tk_widget()
            )

            self.chart_widget.pack(
                anchor="center",
                padx=5,
                pady=5
            )

            self.chart_canvas.draw()

            # Register hover event for pie chart.
            if chart_type == "Pie Chart":

                self.hover_connection = (
                    self.chart_canvas.mpl_connect(
                        "motion_notify_event",
                        self._pie_hover_callback
                    )
                )

                self.hover_annotation = annotation

            self.chart_inner.update_idletasks()

            self.chart_area.configure(
                scrollregion=self.chart_area.bbox("all")
            )

            self.chart_area.xview_moveto(0)
            self.chart_area.yview_moveto(0)

            self.status_var.set(
                f"{chart_type} generated successfully."
            )

        except Exception as error:

            messagebox.showerror(
                "Chart Error",
                str(error)
            )

    # =====================================================
    # REPORT EXPORT
    # =====================================================

    def export_report(self):

        if self.report is None:

            messagebox.showwarning(
                "No Report",
                "Generate a report first."
            )
            return

        filename = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[
                ("Excel File", "*.xlsx"),
                ("CSV File", "*.csv")
            ]
        )

        if not filename:
            return

        try:

            if filename.lower().endswith(".csv"):

                self.report.to_csv(
                    filename,
                    index=False,
                    encoding="utf-8-sig"
                )

            else:

                self.report.to_excel(
                    filename,
                    index=False
                )

            messagebox.showinfo(
                "Export Complete",
                f"Report saved:\n{filename}"
            )

        except Exception as error:

            messagebox.showerror(
                "Export Error",
                str(error)
            )

    # =====================================================
    # CHART EXPORT
    # =====================================================

    def export_chart(self):

        if self.chart_figure is None:

            messagebox.showwarning(
                "No Chart",
                "Generate a chart first."
            )
            return

        filename = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[
                ("PNG Image", "*.png")
            ]
        )

        if not filename:
            return

        try:

            self.chart_figure.savefig(
                filename,
                dpi=300,
                bbox_inches="tight"
            )

            messagebox.showinfo(
                "Export Complete",
                f"Chart saved:\n{filename}"
            )

        except Exception as error:

            messagebox.showerror(
                "Export Error",
                str(error)
            )

    # =====================================================
    # CLEAR PREVIEWS
    # =====================================================

    def clear_table(self):

        self.table.delete(
            *self.table.get_children()
        )

        self.table["columns"] = ()

    def clear_chart(self):

        if self.chart_canvas is not None:

            if self.hover_connection is not None:
                self.chart_canvas.mpl_disconnect(
                    self.hover_connection
                )

            self.chart_canvas.get_tk_widget().destroy()

        if self.chart_figure is not None:
            self.chart_figure.clear()

        self.chart_canvas = None
        self.chart_widget = None
        self.chart_figure = None
        self.hover_connection = None
        self.hover_annotation = None

        for widget in self.chart_inner.winfo_children():
            widget.destroy()


    # =====================================================
    # RESET
    # =====================================================

    def reset_application(self):

        self.df = None
        self.report = None
        self.source_path = None

        self.file_var.set("")
        self.group_var.set("")
        self.value_var.set("")

        self.group_combo["values"] = []
        self.value_combo["values"] = []

        self.summary_var.set(
            "Rows: — | Columns: —"
        )

        self.clear_table()
        self.clear_chart()

        self.status_var.set(
            "Application reset. Select a dataset."
        )


# =========================================================
# APPLICATION ENTRY POINT
# =========================================================

def main():

    root = tk.Tk()

    DataAnalyzer(root)

    root.mainloop()


if __name__ == "__main__":
    main()
