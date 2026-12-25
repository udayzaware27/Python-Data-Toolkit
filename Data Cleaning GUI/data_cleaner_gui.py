"""Dynamic Data Cleaning GUI | CSV, Excel, JSON and JSONL

Install: python3 -m pip install pandas openpyxl
Run:     python3 data_cleaner_gui.py
"""

import json
import re
import threading
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import pandas as pd


OPTIONS = {
    "duplicates": "Remove duplicate rows",
    "blank_rows": "Remove blank rows",
    "trim": "Trim leading/trailing spaces",
    "title": "Convert text to Title Case",
    "whitespace": "Normalize repeated spaces",
    "special": "Remove selected special characters",
    "empty_columns": "Remove completely empty columns",
    "constant_columns": "Remove constant-value columns",
    "column_names": "Clean column names",
    "drop_missing": "Remove rows containing missing values",
    "drop_all_missing": "Remove rows where all values are missing",
    "fill_zero": "Fill numeric missing values with 0",
    "fill_mean": "Fill numeric missing values with mean",
    "fill_median": "Fill numeric missing values with median",
    "fill_mode": "Fill missing values with mode",
    "negative_mean": "Replace negative numeric values with non-negative column mean",
    "outlier_remove": "Remove rows containing IQR outliers",
    "outlier_cap": "Cap outliers at IQR lower/upper limits",
    "inf_nan": "Replace +inf/-inf with NaN",
    "inf_zero": "Replace +inf/-inf with 0",
    "inf_drop": "Remove rows containing +inf/-inf",
}
INFINITY_OPTIONS = {"inf_nan", "inf_zero", "inf_drop"}
SUPPORTED = {".csv", ".xlsx", ".xlsm", ".json", ".jsonl"}


def clean_dataframe(frame, selected):
    """Apply selected operations to a DataFrame without modifying its input."""
    df = frame.copy()

    # Identify numeric and text representations of infinity.
    inf_masks = {}
    for col in df.columns:
        values = df[col]
        mask = values.isin([float("inf"), float("-inf")])
        if values.dtype == "object" or pd.api.types.is_string_dtype(values):
            text_mask = values.astype("string").str.strip().str.lower().isin(
                {"inf", "+inf", "-inf", "infinity", "+infinity", "-infinity"}
            )
            mask = mask | text_mask.fillna(False)
        inf_masks[col] = mask

    if "inf_nan" in selected:
        for col, mask in inf_masks.items():
            if mask.any():
                df[col] = df[col].mask(mask, float("nan"))
    elif "inf_zero" in selected:
        for col, mask in inf_masks.items():
            if mask.any():
                df[col] = df[col].mask(mask, 0)
    elif "inf_drop" in selected:
        rows = pd.Series(False, index=df.index)
        for mask in inf_masks.values():
            rows |= mask
        df = df.loc[~rows]

    if "empty_columns" in selected:
        df = df.dropna(axis=1, how="all")
    if "constant_columns" in selected:
        df = df.loc[:, df.nunique(dropna=False) > 1]
    if "column_names" in selected:
        names, counts = [], {}
        for col in df.columns:
            name = re.sub(r"[^\w]", "", re.sub(r"\s+", "_", str(col).strip())) or "column"
            counts[name] = counts.get(name, 0) + 1
            names.append(name if counts[name] == 1 else f"{name}_{counts[name]}")
        df.columns = names

    text_cols = df.select_dtypes(include=["object", "string"]).columns
    for col in text_cols:
        if "trim" in selected:
            df[col] = df[col].map(lambda x: x.strip() if isinstance(x, str) else x)
        if "whitespace" in selected:
            df[col] = df[col].map(
                lambda x: re.sub(r"\s+", " ", x).strip() if isinstance(x, str) else x
            )
        if "title" in selected:
            df[col] = df[col].map(lambda x: x.title() if isinstance(x, str) else x)
        if "special" in selected:
            df[col] = df[col].map(
                lambda x: re.sub(r"[^\w\s.,@&'()/+-]", "", x) if isinstance(x, str) else x
            )

    if "duplicates" in selected:
        df = df.drop_duplicates()
    if "blank_rows" in selected and len(df.columns):
        nonblank = df.apply(
            lambda col: col.map(
                lambda x: False if pd.isna(x) else (bool(x.strip()) if isinstance(x, str) else True)
            )
        ).any(axis=1)
        df = df.loc[nonblank]

    if "drop_missing" in selected:
        df = df.dropna(how="any")
    if "drop_all_missing" in selected:
        df = df.dropna(how="all")

    numeric_cols = df.select_dtypes(include="number").columns

    # Replace negative numeric values with the mean of non-negative values
    # in the same column. If a column has no non-negative observations,
    # leave its negative values unchanged because no valid replacement mean exists.
    if "negative_mean" in selected:
        for col in numeric_cols:
            non_negative = df.loc[df[col] >= 0, col].dropna()
            if not non_negative.empty:
                column_mean = non_negative.mean()
                df.loc[df[col] < 0, col] = column_mean

    for col in numeric_cols:
        if "fill_zero" in selected:
            df[col] = df[col].fillna(0)
        elif "fill_mean" in selected and df[col].notna().any():
            df[col] = df[col].fillna(df[col].mean())
        elif "fill_median" in selected and df[col].notna().any():
            df[col] = df[col].fillna(df[col].median())

    # Detect outliers independently in each numeric column using the IQR rule.
    # Standard limits: Q1 - 1.5*IQR and Q3 + 1.5*IQR.
    numeric_cols = df.select_dtypes(include="number").columns
    if "outlier_remove" in selected or "outlier_cap" in selected:
        outlier_rows = pd.Series(False, index=df.index)
        for col in numeric_cols:
            values = df[col].dropna()
            if values.empty:
                continue
            q1 = values.quantile(0.25)
            q3 = values.quantile(0.75)
            iqr = q3 - q1
            lower_limit = q1 - 1.5 * iqr
            upper_limit = q3 + 1.5 * iqr

            if "outlier_remove" in selected:
                outlier_rows |= (df[col] < lower_limit) | (df[col] > upper_limit)
            else:
                df[col] = df[col].clip(lower=lower_limit, upper=upper_limit)

        if "outlier_remove" in selected:
            df = df.loc[~outlier_rows]

    if "fill_mode" in selected:
        for col in df.columns:
            modes = df[col].mode(dropna=True)
            if not modes.empty:
                df[col] = df[col].fillna(modes.iloc[0])

    return df


def clean_json(source, output, selected):
    with source.open(encoding="utf-8-sig") as f:
        data = json.load(f)

    if isinstance(data, list):
        frame = pd.json_normalize(data)
        result = clean_dataframe(frame, selected).to_dict("records")
    elif isinstance(data, dict):
        key = next(
            (k for k, v in data.items()
             if isinstance(v, list) and (not v or all(isinstance(x, dict) for x in v))),
            None,
        )
        if key is not None:
            data[key] = clean_dataframe(pd.json_normalize(data[key]), selected).to_dict("records")
            result = data
        else:
            frame = clean_dataframe(pd.json_normalize(data), selected)
            result = frame.to_dict("records")[0] if not frame.empty else {}
    else:
        raise ValueError("JSON must contain an object or an array of records.")

    output.write_text(json.dumps(result, ensure_ascii=False, indent=2, default=str), encoding="utf-8")


def clean_file(source, output, selected, progress):
    suffix = source.suffix.lower()

    if suffix == ".csv":
        first = True
        for chunk in pd.read_csv(source, chunksize=100_000, low_memory=False):
            clean_dataframe(chunk, selected).to_csv(
                output, index=False, mode="w" if first else "a",
                header=first, encoding="utf-8-sig",
            )
            first = False
            progress(f"Processed CSV chunk: {len(chunk):,} rows")
        if first:
            pd.DataFrame().to_csv(output, index=False)

    elif suffix in {".xlsx", ".xlsm"}:
        sheets = pd.read_excel(source, sheet_name=None, engine="openpyxl")
        with pd.ExcelWriter(output, engine="openpyxl") as writer:
            for name, frame in sheets.items():
                clean_dataframe(frame, selected).to_excel(
                    writer, sheet_name=str(name)[:31] or "Sheet1", index=False
                )

    elif suffix == ".jsonl":
        first = True
        for chunk in pd.read_json(source, lines=True, chunksize=100_000):
            clean_dataframe(chunk, selected).to_json(
                output, orient="records", lines=True, force_ascii=False,
                mode="w" if first else "a",
            )
            first = False
        if first:
            output.write_text("", encoding="utf-8")

    elif suffix == ".json":
        clean_json(source, output, selected)


class DataCleanerApp:
    def __init__(self, root):
        self.root = root
        root.title("Dynamic Data Cleaning Automation")
        root.geometry("900x720")
        root.minsize(760, 600)

        self.input_path = tk.StringVar()
        self.output_dir = tk.StringVar()
        self.status = tk.StringVar(value="Select an input file and output folder.")
        self.vars = {key: tk.BooleanVar(value=key in {
            "duplicates", "blank_rows", "trim"
        }) for key in OPTIONS}
        self.buttons = []

        self.build_ui()

    def build_ui(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        main = ttk.Frame(self.root, padding=16)
        main.pack(fill="both", expand=True)

        ttk.Label(
            main, text="Dynamic Data Cleaning Automation",
            font=("Arial", 17, "bold")
        ).pack(anchor="w", pady=(0, 12))

        files = ttk.LabelFrame(main, text="1. File locations", padding=10)
        files.pack(fill="x", pady=(0, 10))
        files.columnconfigure(1, weight=1)

        for row, (label, variable, command, button) in enumerate([
            ("Input file:", self.input_path, self.browse_file, "Browse File"),
            ("Output folder:", self.output_dir, self.browse_folder, "Browse Folder"),
        ]):
            ttk.Label(files, text=label).grid(row=row, column=0, sticky="w", padx=5, pady=7)
            ttk.Entry(files, textvariable=variable).grid(
                row=row, column=1, sticky="ew", padx=6, pady=7
            )
            ttk.Button(files, text=button, command=command).grid(
                row=row, column=2, padx=5, pady=7
            )

        options = ttk.LabelFrame(main, text="2. Cleaning operations", padding=10)
        options.pack(fill="both", expand=True, pady=(0, 10))
        options.columnconfigure((0, 1), weight=1)

        for index, (key, label) in enumerate(OPTIONS.items()):
            ttk.Checkbutton(
                options, text=label, variable=self.vars[key]
            ).grid(
                row=index // 2, column=index % 2,
                sticky="w", padx=8, pady=5
            )

        actions = ttk.Frame(main)
        actions.pack(fill="x", pady=5)

        for label, command in [
            ("Clean Data", self.start_cleaning),
            ("Reset Paths", self.reset_paths),
            ("Reset Checkboxes", self.reset_checkboxes),
        ]:
            button = ttk.Button(actions, text=label, command=command)
            button.pack(side="left", padx=(0, 9))
            self.buttons.append(button)

        self.progress = ttk.Progressbar(main, mode="indeterminate")
        self.progress.pack(fill="x", pady=(10, 5))
        ttk.Label(main, textvariable=self.status, wraplength=850).pack(anchor="w")

    def browse_file(self):
        path = filedialog.askopenfilename(
            filetypes=[
                ("Supported files", "*.xlsx *.xlsm *.csv *.json *.jsonl"),
                ("All files", "*.*"),
            ]
        )
        if path:
            self.input_path.set(path)
            if not self.output_dir.get():
                self.output_dir.set(str(Path(path).parent))

    def browse_folder(self):
        path = filedialog.askdirectory()
        if path:
            self.output_dir.set(path)

    def reset_paths(self):
        self.input_path.set("")
        self.output_dir.set("")
        self.status.set("File paths cleared.")

    def reset_checkboxes(self):
        for var in self.vars.values():
            var.set(False)
        self.status.set("All cleaning options unchecked.")

    def start_cleaning(self):
        source = Path(self.input_path.get().strip())
        folder_text = self.output_dir.get().strip()

        if not source.is_file():
            messagebox.showerror("Input required", "Please select a valid input file.")
            return
        if not folder_text or not Path(folder_text).is_dir():
            messagebox.showerror("Output required", "Please select a valid output folder.")
            return
        if source.suffix.lower() not in SUPPORTED:
            messagebox.showerror("Unsupported file", "Choose XLSX, XLSM, CSV, JSON or JSONL.")
            return

        selected = {key for key, var in self.vars.items() if var.get()}
        if not selected:
            messagebox.showwarning("No operations", "Select at least one cleaning option.")
            return
        if len(selected & {"outlier_remove", "outlier_cap"}) > 1:
            messagebox.showwarning(
                "Choose one outlier option",
                "Select either outlier removal or outlier capping, not both.",
            )
            return
        if len(selected & INFINITY_OPTIONS) > 1:
            messagebox.showwarning(
                "Choose one infinity option",
                "Select only one of the three infinity-handling operations.",
            )
            return

        output = Path(folder_text) / f"{source.stem}_cleaned{source.suffix.lower()}"
        if output.resolve() == source.resolve():
            messagebox.showerror("Invalid output", "Output cannot overwrite the input file.")
            return

        for button in self.buttons:
            button.configure(state="disabled")
        self.progress.start(10)
        self.status.set("Cleaning started...")

        threading.Thread(
            target=self.worker,
            args=(source, output, selected),
            daemon=True,
        ).start()

    def worker(self, source, output, selected):
        try:
            clean_file(
                source, output, selected,
                lambda message: self.root.after(0, self.status.set, message),
            )
            self.root.after(0, self.finish, output)
        except Exception as exc:
            self.root.after(0, self.fail, str(exc))

    def finish(self, output):
        self.progress.stop()
        for button in self.buttons:
            button.configure(state="normal")
        self.status.set(f"Completed: {output}")
        messagebox.showinfo("Cleaning completed", f"Cleaned file saved:\n{output}")

    def fail(self, error):
        self.progress.stop()
        for button in self.buttons:
            button.configure(state="normal")
        self.status.set("Cleaning failed.")
        messagebox.showerror("Cleaning failed", error)


def main():
    root = tk.Tk()
    DataCleanerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
