from fastapi import APIRouter, HTTPException, status
from typing import List
from datetime import datetime

from app.database import conn, cursor
from app.models import (
    TaskCreate, TaskUpdate, TaskResponse,
    TaskUpdateCreate, TaskUpdateResponse
)

router = APIRouter(prefix="/tasks", tags=["Tasks"])

# Create a Task (Admin / Superadmin)

@router.post("/create", status_code=status.HTTP_201_CREATED)
def create_task(data: TaskCreate):
    try:
        query = """
        INSERT INTO tasks (
            title, merchant_name, merchant_phone, bank, location,
            problem_type, problem_details, instructions,
            task_type, assigned_to, assigned_by, priority
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING id;
        """

        cursor.execute(query, (
            data.title, data.merchant_name, data.merchant_phone,
            data.bank, data.location, data.problem_type,
            data.problem_details, data.instructions, data.task_type,
            data.assigned_to, data.assigned_by, data.priority
        ))

        # Fetch the generated id
        new_id_row = cursor.fetchone()
        conn.commit()

        

        return {
            "message": "Task created successfully"
            
        }

    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"DB Insert Error: {str(e)}")
    
# Get all tasks
    
@router.get("/all", response_model=List[TaskResponse])
def get_all_tasks():
    cursor.execute("SELECT * FROM tasks ORDER BY id DESC")
    rows = cursor.fetchall()

    return [TaskResponse(**dict(row)) for row in rows]

# Get assign task
@router.get("/assigned/{user_id}", response_model=List[TaskResponse])
def get_assigned_tasks(user_id: int):
    cursor.execute("""
        SELECT * FROM tasks 
        WHERE assigned_to = %s
        ORDER BY id DESC
    """, (user_id,))

    rows = cursor.fetchall()
    return [TaskResponse(**dict(row)) for row in rows]

# Update Task
@router.put("/update/{task_id}")
def update_task(task_id: int, data: TaskUpdate):
    try:
        query = """
        UPDATE tasks SET
            status = COALESCE(%s, status),
            start_time = COALESCE(%s, start_time),
            finish_time = COALESCE(%s, finish_time),
            update_time = NOW()
        WHERE id = %s;
        """

        cursor.execute(query, (
            data.status, data.start_time, data.finish_time, task_id
        ))

        conn.commit()

        return {"message": "Task updated successfully"}

    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    
#   Add a Task Update (History Log)
@router.post("/update-log/{task_id}")
def add_update_log(task_id: int, data: TaskUpdateCreate):
    try:
        query = """
        INSERT INTO task_updates (
            task_id, updated_by, status, update_text
        )
        VALUES (%s, %s, %s, %s)
        RETURNING id;
        """

        cursor.execute(query, (
            task_id, data.updated_by, data.status, data.update_text
        ))

        new_id = cursor.fetchone()[0]
        conn.commit()

        return {"message": "Task update saved", "update_id": new_id}

    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))

# Get All Update Logs of a Task  
@router.get("/updates/{task_id}", response_model=List[TaskUpdateResponse])
def get_update_logs(task_id: int):
    cursor.execute("""
        SELECT * FROM task_updates
        WHERE task_id = %s
        ORDER BY id ASC
    """, (task_id,))

    rows = cursor.fetchall()
    return [TaskUpdateResponse(**dict(row)) for row in rows]

#Mark Task as Completed

@router.put("/complete/{task_id}")
def complete_task(task_id: int, observation: str):
    try:
        cursor.execute("""
            UPDATE tasks
            SET 
                status = 'completed',
                finish_time = NOW(),
                update_time = NOW()
            WHERE id = %s
        """, (task_id,))

        # also add a final update log
        cursor.execute("""
            INSERT INTO task_updates (task_id, updated_by, status, update_text)
            VALUES (%s, %s, %s, %s)
        """, (task_id, 0, 'completed', observation))

        conn.commit()

        return {"message": "Task marked as completed"}

    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))


