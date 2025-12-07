# Atlys Task Management API

A robust, production-ready task management API built with FastAPI, featuring advanced filtering, task dependencies, and analytics capabilities.

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- PostgreSQL (for production) or SQLite (for testing)

### Installation

1. **Clone the repository**
```bash
git clone <repository-url>
cd atlys-assignment
```

2. **Install dependencies**
```bash
pip install -r requirements.txt
```

3. **Configure environment**
```bash
# Copy and configure environment variables
cp .env.example .env
```

**For Testing (SQLite):**
```env
USE_POSTGRES=false
DATABASE_URL=sqlite:///./atlys.db
```

**For Production (PostgreSQL):**
```env
USE_POSTGRES=true
DATABASE_URL=postgresql://user:password@host:port/database
```

4. **Run the application**
```bash
uvicorn main:app --reload
```

5. **Access API documentation**
- Swagger UI: http://localhost:8000/docs

## 📚 API Endpoints

### Authentication
- `POST /api/v1/auth/register` - Register new user
- `POST /api/v1/auth/login` - Login and get tokens
- `POST /api/v1/auth/refresh` - Refresh access token

### Tasks
- `POST /api/v1/tasks` - Create task
- `GET /api/v1/tasks` - List tasks (with pagination)
- `GET /api/v1/tasks/{id}` - Get task details
- `PUT /api/v1/tasks/{id}` - Update task
- `DELETE /api/v1/tasks/{id}` - Delete task
- `PUT /api/v1/tasks/bulk-update` - Bulk update tasks
- `POST /api/v1/tasks/filter` - Advanced task filtering

### Analytics
- `GET /api/v1/analytics/distribution` - Task distribution statistics
- `GET /api/v1/analytics/overdue` - Overdue tasks per user

## 🎯 Key Features

### 1. Advanced Task Filtering with AND/OR Logic

**Why this feature was chosen:**

Advanced filtering is the most critical feature for task management systems because it directly impacts user productivity and system usability. In production environments, teams regularly deal with hundreds or thousands of tasks, making efficient search and filtering capabilities essential.

**Key Benefits:**
- **Scalability**: Handles large task volumes efficiently with multi-criteria filtering (status, priority, assignee, dates, tags, dependencies)
- **Flexibility**: AND/OR logic allows users to construct complex queries matching their exact needs
- **Time Efficiency**: Reduces manual task searching from minutes to seconds
- **Decision Support**: Enables quick identification of task patterns and bottlenecks

### 2. Task Dependencies (Blocking Relationships)

**Why this feature was chosen:**

Task dependencies represent one of the most fundamental aspects of real-world project management. This feature was selected because it addresses a critical gap in basic task management systems and provides tangible value to users.

**Key Benefits:**
- **Real-World Accuracy**: Models actual project workflows where tasks have sequential relationships (e.g., "Code review must complete before deployment")
- **Workflow Visualization**: Teams can see blocking relationships and understand task sequencing at a glance
- **Bottleneck Prevention**: Identifies critical path tasks and potential project delays before they impact deadlines
- **User Clarity**: Provides clear context on why tasks cannot be started and what prerequisites must be met

### 3. Task Distribution & Overdue Analytics

**Why this feature was chosen:**

Analytics capabilities transform raw task data into actionable insights that drive team performance and project success. This feature was selected because it provides the strategic overview necessary for effective project management.

**Key Benefits:**
- **Sprint Planning Support**: Provides comprehensive task distribution metrics across statuses, priorities, and team members, enabling data-driven sprint planning
- **Workload Optimization**: Identifies workload imbalances, allowing managers to redistribute tasks and prevent team member burnout
- **Performance Monitoring**: Tracks overdue tasks per user, highlighting bottlenecks and areas requiring additional support or resources
- **Strategic Decision Making**: Enables informed decisions about resource allocation, deadline adjustments, and project timeline management

## 🏗️ Architecture

- **Framework**: FastAPI
- **ORM**: SQLAlchemy 2.0
- **Database**: PostgreSQL (production) / SQLite (testing)
- **Authentication**: JWT with refresh tokens
- **Concurrency**: Pessimistic locking with `with_for_update()`

## 🔒 Security Features

- JWT-based authentication with access and refresh tokens
- Role-based access control (User, Admin)
- Permission-based authorization
- Password hashing with bcrypt
- Concurrency-safe operations with database-level locking
