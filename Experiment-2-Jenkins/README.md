# Experiment 2: Continuous Integration Using Jenkins and GitHub

## Aim
To implement Continuous Integration (CI) using Jenkins by connecting a GitHub repository and automatically executing Python test cases.

## Project Details
- **Project:** Flask Task Manager
- **GitHub Repository:** [GITEXP-01](https://github.com/varshamaralingannavar-bot/GITEXP-01)
- **Jenkins Job:** Flask-Task-Manager-Build
- **Build Tool:** Jenkins Freestyle Project
- **Testing Framework:** Pytest
- **Programming Language:** Python

## Procedure
1. Installed and configured Jenkins on Windows.
2. Created a Freestyle project in Jenkins.
3. Connected Jenkins to the GitHub repository.
4. Configured Jenkins to fetch source code from the `main` branch.
5. Configured Python dependency installation using `requirements.txt`.
6. Added a build step to execute automated tests using Pytest.
7. Triggered the build using the Build Now option.
8. Verified the test results in Jenkins Console Output.

## Commands Used

Install dependencies:
```bash
python -m pip install -r requirements.txt
```

Execute automated tests:
```bash
python -m pytest
```

## Result
Successfully implemented Continuous Integration using Jenkins and GitHub.

- **Total test cases:** 65
- **Passed:** 65
- **Failed:** 0
- **Build status:** SUCCESS
- **Build number:** #4

## Screenshots
The `Screenshots` folder contains:
1. GitHub repository
2. Jenkins Dashboard
3. Jenkins Build Console Output

## Conclusion
Jenkins was successfully integrated with GitHub to automate the testing process of the Flask Task Manager application. All 65 test cases passed successfully.