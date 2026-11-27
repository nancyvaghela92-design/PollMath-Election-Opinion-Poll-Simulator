# PollMath – Election and Opinion Poll Simulator

**An Interactive Election Simulation, Opinion Polling and Statistical Analysis Platform**

PollMath is an educational web application developed using Python and Flask. It demonstrates how election simulations, opinion polls, sampling techniques, and statistical methods can be used to understand public opinion and analyze survey results.

The application combines statistical experiments, interactive simulations, CSV data handling, and SQLite database operations in one platform.

---

# Table of Contents

1. [Project Overview](#1-project-overview)
2. [About the Project](#2-about-the-project)
   - [Problem Statement](#21-problem-statement)
   - [Proposed Solution](#22-proposed-solution)
   - [Core Objectives](#23-core-objectives)
3. [Application Modules](#3-application-modules)
4. [Visual Presentation and Screenshots](#4-visual-presentation-and-screenshots)
5. [Key Features](#5-key-features)
6. [Mathematical and Statistical Foundations](#6-mathematical-and-statistical-foundations)
7. [Technology Stack](#7-technology-stack)
8. [System Architecture](#8-system-architecture)
9. [Project Structure](#9-project-structure)
10. [Getting Started](#10-getting-started)
11. [Usage Guide and Demonstration](#11-usage-guide-and-demonstration)
12. [Database Design](#12-database-design)
13. [CSV Data Import](#13-csv-data-import)
14. [Educational Applications](#14-educational-applications)
15. [Limitations](#15-limitations)
16. [Future Improvements](#16-future-improvements)
17. [Project Presentation](#17-project-presentation)
18. [Author](#18-author)

---

# 1. Project Overview

PollMath is an interactive election and opinion poll simulator designed to demonstrate statistical concepts through practical experiments.

The application allows users to simulate elections, conduct repeated opinion polls, compare sampling methods, analyze survey data, and understand how sample size affects statistical estimates.

It also demonstrates important concepts such as:

- Random sampling
- Sampling bias
- Confidence intervals
- Margin of error
- Central Limit Theorem
- Correlation and regression
- Statistical hypothesis testing
- Database operations

PollMath uses fictional political parties and simulated voter preferences. It is designed for educational purposes and does not predict real election results.

---
## Screenshots

### Home Dashboard
![PollMath Dashboard](dashboard.png)

# 2. About the Project

## 2.1 Problem Statement

Opinion polls and election surveys use statistical sampling to estimate the preferences of a larger population.

However, understanding these concepts theoretically can be difficult for students because:

1. Students may find it difficult to understand how a small sample represents a large population.
2. Sampling bias can affect the accuracy of survey results.
3. Increasing sample size changes the margin of error and precision of estimates.
4. Confidence intervals and statistical calculations can be difficult to understand without practical experiments.
5. Students need an interactive environment to observe statistical concepts.

## 2.2 Proposed Solution

PollMath provides an interactive web-based environment where users can perform election simulations and statistical experiments.

The application provides:

- Simulated election environments.
- Repeated opinion polling experiments.
- Random and biased sampling comparisons.
- Confidence interval experiments.
- Statistical analysis of survey data.
- SQLite database storage.
- CSV data import and export.

## 2.3 Core Objectives

- Understand election simulation using statistical methods.
- Demonstrate the importance of random sampling.
- Study the effects of sampling bias.
- Understand confidence intervals and margins of error.
- Explore the Central Limit Theorem.
- Perform statistical calculations using Python.
- Store and analyze data using SQLite.
- Present statistical results through an interactive web interface.

---

# 3. Application Modules

PollMath contains several modules for election simulation and statistical analysis.

### 3.1 Election Simulator

This module allows users to simulate elections using fictional political parties and voter preferences.

It demonstrates how changes in support and simulated voting patterns can affect election outcomes.

### 3.2 Opinion Poll Lab

This module allows users to conduct repeated polls using different sample sizes.

Users can compare estimated support with known simulated population preferences.

### 3.3 Vote and Data Analysis

This module supports survey data handling and analysis.

It includes CSV data import and analysis of voter preferences and demographic information.

### 3.4 Results Dashboard

The results section presents the outcomes of simulations and statistical experiments.

### 3.5 Assignment Lab

The Assignment Lab demonstrates statistical concepts through practical experiments, including:

- Repeated polling experiments.
- Confidence interval coverage.
- Random sampling versus biased sampling.
- Weighted poll aggregation.
- Central Limit Theorem experiments.
- Proportional stratified sampling.
- Reservoir sampling (Algorithm R).
- SQL-based random sampling.

---

# 4. Visual Presentation and Screenshots

The application provides an interactive web interface for exploring election and polling experiments.

### 4.1 Dashboard

![PollMath Dashboard](screenshots/dashboard.png)

### 4.2 Election Simulator

![Election Simulator](screenshots/election-simulator.png)

### 4.3 Opinion Poll Lab

![Opinion Poll Lab](screenshots/opinion-poll.png)

### 4.4 Results and Analysis

![Results Dashboard](screenshots/results.png)

---

# 5. Key Features

| Feature | Description |
|---|---|
| Election Simulation | Simulates election outcomes using fictional voter preferences |
| Opinion Polling | Conducts repeated polling experiments |
| Sample Size Comparison | Studies the effect of sample size on estimates |
| Confidence Intervals | Demonstrates 95% confidence interval coverage |
| Sampling Bias | Compares random sampling and biased sampling |
| Poll Aggregation | Demonstrates weighted average poll aggregation |
| Central Limit Theorem | Explores sampling distributions |
| CSV Import | Imports survey data from CSV files |
| SQLite Database | Stores population and sample records |
| Data Export | Exports poll data and reports |

---

# 6. Mathematical and Statistical Foundations

PollMath demonstrates important probability and statistics concepts through practical experiments.

## 6.1 Basic Probability

Probability measures the likelihood of an event occurring.

\[
P(A)=\frac{\text{Favourable Outcomes}}{\text{Total Outcomes}}
\]

## 6.2 Sample Mean

The sample mean calculates the average value of observations.

\[
\bar{x}=\frac{\sum x_i}{n}
\]

Where:

- \(x_i\) = Individual observation
- \(n\) = Number of observations

## 6.3 Sample Proportion

The sample proportion estimates the fraction of a sample supporting a particular option.

\[
\hat{p}=\frac{x}{n}
\]

Where:

- \(x\) = Number of favourable responses
- \(n\) = Total sample size

## 6.4 Standard Error

The standard error measures the variability of a sample proportion across repeated samples.

For a simple random sample under the usual independent-sampling approximation:

\[
SE(\hat{p})=\sqrt{\frac{\hat{p}(1-\hat{p})}{n}}
\]

## 6.5 Confidence Interval

A confidence interval gives a range of plausible values for a population proportion.

A common approximate 95% interval is:

\[
\hat{p}\pm1.96\times SE(\hat{p})
\]

## 6.6 Margin of Error

The margin of error represents the approximate distance from the sample estimate to a confidence interval boundary.

\[
MOE=1.96\times SE(\hat{p})
\]

## 6.7 Correlation

Correlation measures the strength and direction of the relationship between two variables.

\[
r=\frac{\operatorname{Cov}(X,Y)}{\sigma_X\sigma_Y}
\]

## 6.8 Central Limit Theorem

The Central Limit Theorem explains how the distribution of sample means tends toward a normal distribution as sample size increases, under suitable conditions.

PollMath demonstrates this concept through repeated sampling experiments.

*Note: These equations explain the statistical concepts used in the project. The exact interval method and assumptions should be considered when interpreting results.*

---

# 7. Technology Stack

| Layer | Technology | Purpose |
|---|---|---|
| Programming Language | Python | Application logic and calculations |
| Backend Framework | Flask | Web application and routing |
| Frontend | HTML | Web page structure |
| Styling | CSS | Interface design |
| Interactivity | JavaScript | Interactive elements |
| Numerical Computing | NumPy | Numerical operations and simulations |
| Scientific Computing | SciPy | Statistical calculations |
| Database | SQLite | Data storage |
| Data Format | CSV | Survey data import and export |

---

# 8. System Architecture

PollMath follows a simple web application architecture.

### 8.1 Architecture Diagram

```text
             USER
               |
               v
        WEB BROWSER
               |
               v
       HTML + CSS + JavaScript
               |
               v
          FLASK APP
               |
       -----------------
       |       |       |
       v       v       v
   Election  Polling  Statistical
  Simulation  Module   Analysis
       |       |       |
       -----------------
               |
               v
       NUMPY + SCIPY
               |
               v
          SQLITE DB
               |
               v
       RESULTS AND REPORTS
```

### 8.2 Data Flow

1. The user opens the PollMath web application.
2. Flask handles the requested page and application operations.
3. Users select an election simulation or polling experiment.
4. Python performs the required statistical calculations.
5. NumPy and SciPy support numerical and statistical operations.
6. SQLite stores population and sample records.
7. The application presents the results through the web interface.

---

# 9. Project Structure

```text
PollMath/
│
├── PollMath_Complete.py
│
├── README.md
│
├── requirements.txt
│
├── .gitignore
│
├── screenshots/
│   ├── dashboard.png
│   ├── election-simulator.png
│   ├── opinion-poll.png
│   └── results.png
│
└── presentation/
    └── PollMath_Presentation.pptx
```

**Generated automatically when the application runs:**

```text
pollmath_assignment.db
responses.csv
```

The database and live response file are generated application data and are not included in the GitHub repository.

---

# 10. Getting Started

## 10.1 Prerequisites

Install the following before running the application:

- Python 3.10 or newer
- pip
- Git
- Visual Studio Code (recommended)

## 10.2 Clone the Repository

```bash
git clone https://github.com/nancyvaghela92-design/PollMath-Election-Opinion-Poll-Simulator.git
```

Navigate to the project folder:

```bash
cd PollMath-Election-Opinion-Poll-Simulator
```

## 10.3 Install Dependencies

```bash
pip install -r requirements.txt
```

## 10.4 Run the Application

```bash
python PollMath_Complete.py
```

## 10.5 Open the Application

Open your browser and visit:

```text
http://127.0.0.1:5000
```

Keep the terminal running while using the application.

---

# 11. Usage Guide and Demonstration

Follow this sequence to demonstrate the project:

### Step 1: Open the Dashboard

Explore the main interface and available application modules.

### Step 2: Run an Election Simulation

Select the election simulation module and explore the simulated election outcomes.

### Step 3: Conduct Opinion Polls

Run polling experiments and compare different sample sizes.

### Step 4: Explore Sampling Bias

Compare random sampling with phone-owner-only sampling.

### Step 5: Study Confidence Intervals

Run repeated polling experiments and examine confidence interval coverage.

### Step 6: Explore the Central Limit Theorem

Observe how repeated sampling produces a sampling distribution.

### Step 7: Explore the Database

Understand how SQLite stores population and sample records.

---

# 12. Database Design

PollMath uses SQLite for local database management.

The application automatically creates a database named:

```text
pollmath_assignment.db
```

### Main Database Tables

| Table | Purpose |
|---|---|
| population | Stores simulated population data |
| sample_records | Stores selected sample records |

The database supports SQL-based sampling experiments and data storage.

---

# 13. CSV Data Import

PollMath supports CSV files for importing survey responses.

The supported fields include:

```csv
party,area,age,news_hours,interest
Comet Party,Urban,25,10,8
River Party,Rural,32,5,6
Mountain Party,Urban,21,8,7
```

The fields represent:

- `party`: Selected fictional party.
- `area`: Urban or Rural area.
- `age`: Respondent age.
- `news_hours`: News consumption information.
- `interest`: Interest value.

---

# 14. Educational Applications

PollMath can be used to understand:

- Probability and statistics.
- Election simulation.
- Opinion polling.
- Random sampling.
- Sampling bias.
- Confidence intervals.
- Margin of error.
- Central Limit Theorem.
- Statistical data analysis.
- Database management.

---

# 15. Limitations

- The application uses fictional political parties and simulated voter preferences.
- Simulated results do not represent actual public opinion.
- Statistical estimates depend on the sampling method and assumptions.
- The application is designed as an educational project, not a professional polling system.
- The Flask development server is intended for local development.

---

# 16. Future Improvements

Possible future enhancements include:

- Improved interactive visualizations.
- Additional statistical experiments.
- More sampling techniques.
- Enhanced reporting and data export.
- User authentication.
- Cloud deployment.
- Improved mobile responsiveness.

---

# 17. Project Presentation

The PowerPoint presentation explains the project concept, objectives, technologies, implementation, and statistical experiments.

📊 **[View PollMath PowerPoint Presentation](PollMath.pdf)**

---

# 18. Author

**Developed as a BTech Information Technology project by
-vyas jainam
-vaghela nancy
-vala dhruv
-patel feni
-purvrajsingh
-varmora darshan.**

**Project Name:** PollMath – Election and Opinion Poll Simulator

**Main Technologies:** Python, Flask, NumPy, SciPy, SQLite, HTML, CSS and JavaScript.

---

## Important Disclaimer

PollMath is an educational simulation project. All political parties and simulated voter preferences are fictional. The application is not intended to predict or represent actual election outcomes.

---

⭐ If you find this project useful for learning probability, statistics, and polling concepts, feel free to explore the repository!
