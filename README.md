# PollMath – Election and Opinion Poll Simulator

An interactive web-based project built using **Python, Flask, HTML, CSS, JavaScript, NumPy, SciPy, and SQLite**. PollMath demonstrates how elections and opinion polls can be simulated and analyzed using statistical methods.

## Project Overview

PollMath is an educational election and opinion poll simulator. It allows users to simulate elections, conduct repeated polls, analyze survey data, and understand how sampling methods affect poll results.

The project uses fictional political parties and simulated voter data. It is designed for learning statistics and data analysis, not for predicting real election results.

## Features

### 1. Election Simulator
- Simulate an election with three fictional political parties.
- Adjust party support percentages.
- Change local seat-to-seat swing.
- Explore urban and rural support differences.
- Run 500 simulated elections to estimate possible outcomes.

### 2. Opinion Poll Lab
- Run 1,000 separate polls.
- Select the number of voters in each poll.
- Compare poll results with the known simulated support.
- Explore sampling variation and margins of error.
- Study 95% confidence-interval coverage.

### 3. Vote and Data Analysis
- Work with simulated or imported survey data.
- Import CSV survey files.
- Analyze voter preferences and demographic information.
- Explore distributions and statistical relationships.

### 4. Statistical Analysis
- Mean, median, and mode.
- Mean deviation and standard deviation.
- Correlation and linear regression.
- Hypothesis testing.
- Confidence intervals and p-values.
- Visual charts and statistical summaries.

### 5. Assignment Lab
- Fixed simulated population with known preferences.
- 10,000 repeated polls and confidence-interval coverage.
- Random sampling versus phone-owner-only sampling.
- Weighted average poll aggregation.
- Central Limit Theorem experiment.
- SQLite population and sample-record tables.
- SQL random sampling.
- Proportional stratified sampling.
- Reservoir sampling (Algorithm R).

### 6. Data Export
- Export poll data as CSV.
- Generate a text report.

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| Flask | Web application framework |
| HTML | Web page structure |
| CSS | Website styling |
| JavaScript | Interactive website elements |
| NumPy | Numerical calculations and simulations |
| SciPy | Statistical calculations |
| SQLite | Database management |

## Project Setup and Installation

### Step 1: Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
```

Replace the URL with your actual GitHub repository URL.

### Step 2: Open the project folder

```bash
cd PollMath
```

### Step 3: Install dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Run the application

```bash
python PollMath_Complete.py
```

### Step 5: Open the website

Open your browser and visit:

```text
http://127.0.0.1:5000
```

## Database

PollMath automatically creates an SQLite database named `pollmath_assignment.db` when the application initializes.

The database includes:

- `population` – stores the simulated population.
- `sample_records` – stores records selected during sampling experiments.

The application also uses `responses.csv` to store live survey responses.

These generated files are not included in the GitHub repository.

## CSV Data Format

The application supports CSV imports with these fields:

```csv
party,area,age,news_hours,interest
Comet Party,Urban,25,10,8
River Party,Rural,32,5,6
Mountain Party,Urban,21,8,7
```

Use the fictional party names or other valid party choices supported by the application. Areas should be Urban or Rural.

## Educational Purpose

This project demonstrates:
- Election simulation
- Opinion polling
- Random sampling
- Sampling bias
- Confidence intervals
- Central Limit Theorem
- Statistical hypothesis testing
- Correlation and regression
- Database operations

## Important Note

**PollMath is an educational simulation project.** All political parties are fictional, and its results are not intended to represent or forecast actual elections.

## Author

**Developed as a BTech Information Technology project.**

## Future Improvements

- User authentication and accounts.
- More interactive statistical dashboards.
- Additional sampling techniques.
- Improved data visualization.
- Deployment to a cloud hosting platform.

---

⭐ If you find this project useful for learning statistics and polling concepts, feel free to explore the repository!