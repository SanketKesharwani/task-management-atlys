"""
Initialize default roles and permissions in the database.
Run this on application startup to ensure default data exists.
"""
from sqlalchemy.orm import Session
from repository.auth_repository import AuthRepository
from repository.task_repository import TaskRepository
from core.db import SessionLocal


def init_default_roles_and_permissions(db: Session) -> None:
    """
    Initialize default roles and permissions.
    
    Roles:
    - Admin: Create/update/delete any task, bulk update any task
    - User: Create/update/delete own tasks, bulk update own tasks
    
    Permissions:
    - task:create: Create a task
    - task:read: Read own tasks
    - task:update: Update own tasks
    - task:delete: Delete own tasks
    - task:bulk_update: Bulk update tasks
    """
    repo = AuthRepository(db)
    
    try:
        # Create permissions
        permissions = {
            "task:create": {"resource": "task", "action": "create", "description": "Create a task"},
            "task:read": {"resource": "task", "action": "read", "description": "Read own tasks"},
            "task:update": {"resource": "task", "action": "update", "description": "Update own tasks"},
            "task:delete": {"resource": "task", "action": "delete", "description": "Delete own tasks"},
            "task:bulk_update": {"resource": "task", "action": "bulk_update", "description": "Bulk update tasks"},
        }
        
        created_permissions = {}
        for perm_name, perm_data in permissions.items():
            existing = repo.get_permission_by_name(perm_name)
            if not existing:
                perm = repo.create_permission(
                    name=perm_name,
                    resource=perm_data["resource"],
                    action=perm_data["action"],
                    description=perm_data["description"]
                )
                created_permissions[perm_name] = perm
            else:
                created_permissions[perm_name] = existing
        
        # Create roles
        roles = {
            "Admin": {
                "description": "Administrator with full access to all tasks",
                "permissions": list(created_permissions.keys())
            },
            "User": {
                "description": "Regular user with limited access to own tasks",
                "permissions": [
                    "task:create",
                    "task:read",
                    "task:update"
                ]
            }
        }
        
        created_roles = {}
        for role_name, role_data in roles.items():
            existing = repo.get_role_by_name(role_name)
            if not existing:
                role = repo.create_role(name=role_name, description=role_data["description"])
                created_roles[role_name] = role
            else:
                created_roles[role_name] = existing
            
            # Assign permissions to role
            role = created_roles[role_name]
            for perm_name in role_data["permissions"]:
                if perm_name in created_permissions:
                    perm = created_permissions[perm_name]
                    if perm not in role.permissions:
                        repo.assign_permission_to_role(role, perm)
        
        db.commit()
        print("✓ Default roles and permissions initialized successfully")
        
    except Exception as e:
        db.rollback()
        print(f"✗ Error initializing default roles and permissions: {str(e)}")
        raise


def init_sample_tags(db: Session) -> None:
    """
    Initialize sample tags for task categorization.
    
    Sample tags:
    - Frontend: For frontend development tasks
    - Backend: For backend development tasks
    - Bug: For bug fixes
    - Feature: For new features
    - Documentation: For documentation tasks
    - Testing: For testing tasks
    - Urgent: For urgent tasks
    - Review: For tasks requiring review
    """
    repo = TaskRepository(db)
    
    try:
        # Define sample tags with colors
        tags = [
            {"name": "Frontend", "color": "#3B82F6"},  # Blue
            {"name": "Backend", "color": "#10B981"},   # Green
            {"name": "Bug", "color": "#EF4444"},       # Red
            {"name": "Feature", "color": "#8B5CF6"},   # Purple
            {"name": "Documentation", "color": "#F59E0B"},  # Amber
            {"name": "Testing", "color": "#06B6D4"},   # Cyan
            {"name": "Urgent", "color": "#DC2626"},    # Dark Red
            {"name": "Review", "color": "#F97316"},    # Orange
        ]
        
        created_tags = []
        for tag_data in tags:
            existing = repo.get_tag_by_name(tag_data["name"])
            if not existing:
                tag = repo.create_tag(
                    name=tag_data["name"],
                    color=tag_data["color"]
                )
                created_tags.append(tag)
                print(f"  ✓ Created tag: {tag_data['name']}")
            else:
                created_tags.append(existing)
                print(f"  - Tag already exists: {tag_data['name']}")
        
        db.commit()
        print(f"✓ Sample tags initialized successfully ({len(created_tags)} tags)")
        
    except Exception as e:
        db.rollback()
        print(f"✗ Error initializing sample tags: {str(e)}")
        raise


if __name__ == "__main__":
    # Run initialization
    db = SessionLocal()
    try:
        init_default_roles_and_permissions(db)
        init_sample_tags(db)
    finally:
        db.close()

