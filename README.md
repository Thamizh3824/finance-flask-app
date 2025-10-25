# Finance Flask App
#### Video Demo: <URL HERE>
#### Description:

The Finance Flask App is a personal finance management web application designed to help users track their income and expenses efficiently. The app provides an easy-to-use interface for adding, viewing, and analyzing financial transactions. Users can register, log in, and securely manage their accounts, making it suitable for anyone looking to maintain personal financial discipline.

The project is built using **Python** and **Flask** as the backend framework. **SQLAlchemy** is used as the ORM for interacting with an SQLite database, allowing seamless storage and retrieval of user and transaction data. The front-end leverages **Bootstrap 5** for responsive and modern user interfaces, ensuring a consistent look and feel across different devices. **Matplotlib** and **Pandas** are used for data visualization and analysis, providing users with clear insights into their financial habits through charts and summaries.

The main files in the project include:

- **app.py**: This is the core Flask application file. It defines all routes, handles form submissions, manages user sessions, and integrates with the database models. It also handles email functionality for password resets using **Flask-Mail** and token-based secure links through **itsdangerous**. The file includes robust error handling and logging to ensure smooth operation.

- **models.py**: This file defines the database models using SQLAlchemy. There are two main models: `User` and `Transaction`. The `User` model stores user credentials securely, including hashed passwords, and is linked to their transactions. The `Transaction` model captures essential information like date, amount, category (Income or Expense), and description.

- **finance.db**: The SQLite database file that stores all user accounts and their associated transactions.

- **requirements.txt**: Contains all Python dependencies required to run the application, ensuring consistency across development environments.

- **templates/**: This directory contains all HTML templates for the application. Each template extends a common `layout.html` to maintain consistency. Templates include `register.html`, `login.html`, `index.html` (dashboard), `add.html` (add transaction form), `view.html` (transaction reports and charts), `forgot.html` and `reset_password.html` (password recovery), and custom error pages (`404.html` and `500.html`).

- **static/**: Contains static assets like the generated transaction plots (`plot.png`) and can be expanded for additional CSS or JS files.

Design decisions were made to balance functionality, simplicity, and user experience. For example, password hashing with `werkzeug.security` was chosen to enhance security. Flask-Mail with Gmail App Passwords was implemented to handle email-based password recovery safely. For visualizing financial trends, Matplotlib was selected for its flexibility and ease of integration with Flask. The choice of Bootstrap 5 ensures that the interface is responsive and aesthetically pleasing without requiring extensive CSS from scratch.

When adding transactions, users can input the date, amount, category, and description. The app validates these inputs and provides clear feedback through Bootstrap-styled alerts. In the view section, users can filter transactions by date range, and the app computes total income, total expenses, and net savings. The results are displayed in tabular form alongside a dynamic line chart showing income versus expense trends over time.

The project also includes thoughtful error handling. All user-facing errors are communicated with friendly messages, while critical issues are logged using Python’s `logging` module with a rotating file handler. Custom 404 and 500 error pages ensure that even unexpected errors provide a coherent experience for users.

Security was a key consideration. Users must register and log in to access transaction data. Sessions are managed securely using Flask’s built-in session management. Password reset links are time-limited and token-based, preventing unauthorized access. Input fields are validated to prevent improper data entry, and SQLAlchemy ORM prevents SQL injection risks.

Overall, this Finance Flask App demonstrates full-stack web development capabilities, including backend logic, database modeling, front-end design, data visualization, email integration, and security best practices. It is a complete project suitable for showcasing in portfolios, demonstrating both coding skills and attention to user experience.

---

