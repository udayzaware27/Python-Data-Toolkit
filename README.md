# Python-Data-Toolkit
A desktop toolkit for intelligent data cleaning and analysis.

# 📊 Python Data Toolkit

### A Python Desktop Toolkit for Data Cleaning and Data Analysis

Python Data Toolkit is a collection of two independent Python desktop applications designed to simplify data workflows through graphical user interfaces.

It includes a **Data Cleaning GUI** for preprocessing datasets and **DataAnalyzer** for performing data analysis and creating visualizations.

## 🚀 Applications

### 1. Data Cleaning GUI

A desktop application for cleaning and preprocessing datasets.

**Features:**
- Import CSV, Excel, JSON and JSONL files.
- Remove duplicate records and blank rows.
- Trim whitespace and normalize text.
- Convert text to title case.
- Remove special characters.
- Clean column names.
- Remove empty and constant columns.
- Handle missing values using Zero, Mean, Median and Mode.
- Handle infinite values.
- Replace negative numeric values with non-negative column means.
- Detect and handle outliers using the IQR method.
- Remove outlier rows or cap outlier values.
- Export cleaned datasets.

### 2. DataAnalyzer

A desktop application for exploring datasets, generating analytical reports and creating visualizations.

**Features:**
- Import CSV, Excel, JSON and JSONL files.
- Automatically identify numeric and categorical columns.
- Perform group-by analysis.
- Generate reports using SUM, MEAN, MEDIAN, COUNT, MIN and MAX.
- Create Bar, Column, Line and Pie charts.
- Interactive pie charts with category percentages on hover.
- View report and chart previews side by side.
- Export reports in CSV and Excel formats.
- Save charts as PNG images.

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| Tkinter | GUI development |
| Pandas | Data manipulation and analysis |
| NumPy | Numerical operations |
| Matplotlib | Data visualization |
| OpenPyXL | Excel file handling |
| XLRD | Legacy Excel file support |

## 📁 Project Structure

```text
Python-Data-Toolkit/
│
├── Data Analysis GUI/
│   └── data_analyzer.py
│
├── Data Cleaning GUI/
│   └── data_cleaner_gui.py
│
├── Screenshots/
│
├── LICENSE
├── README.md
└── requirements.txt
```

## ⚙️ Installation

**1. Clone the repository**

```bash
git clone https://github.com/udayzaware27/Python-Data-Toolkit.git
```

**2. Navigate to the project directory**

```bash
cd Python-Data-Toolkit
```

**3. Create a virtual environment**

```bash
python3 -m venv .venv
```

**4. Activate the environment**

macOS / Linux:

```bash
source .venv/bin/activate
```

Windows:

```bash
.venv\Scripts\activate
```

**5. Install dependencies**

```bash
python3 -m pip install -r requirements.txt
```

## ▶️ How to Run

**Data Cleaning GUI**

```bash
python3 "Data Cleaning GUI/data_cleaner_gui.py"
```

**DataAnalyzer**

```bash
python3 "Data Analysis GUI/data_analyzer.py"
```

## 📸 Screenshots

Application screenshots are available in the `Screenshots/` directory.

## 🎯 Project Objectives

- Simplify data cleaning and preprocessing.
- Reduce manual effort in preparing datasets.
- Make data analysis accessible through a graphical interface.
- Generate analytical reports and visualizations.
- Provide practical desktop tools for data workflows.

## 🔮 Future Improvements

- Statistical analysis.
- Correlation analysis.
- Advanced data filtering.
- Additional visualization options.
- Automated insights and data quality reports.

## 👨‍💻 Author

**Udaykumar N. Zaware**

- Portfolio: https://udayzaware.in
- GitHub: https://github.com/udayzaware27

## 📄 License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.

---

⭐ If you find this project useful, consider giving it a star!
