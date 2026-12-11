from fastapi import FastAPI, HTTPException, Path, Query
from pydantic1 import BaseModel, field_validator, computed_field, Field, EmailStr
from fastapi.middleware.cors import CORSMiddleware
import json

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True, #allow cookies,
    allow_headers=["*"], #Authorization allow
    allow_methods=["*"]
)

"""
HTTP Methods:
1. GET - To retrieve or display data.
2. POST - To create new data.
3. PUT - To update existing data.
4. PATCH - To partially update data.
5. DELETE - To delete data.
"""
@app.get("/")
def greet():
    return {"hello": "world"}

# Helper function
def get_all():
    with open("students.json","r")  as file:
        return json.load(file)
    
    
def save_data(data):
    with open("students.json","w") as file:
        json.dump(data,file,indent=4)

@app.get("/students")
def get_students():
    return get_all()

# Path parameter is something that you have to pass 
@app.get("/student/{id}")
def get_student(id:str = Path(...,description="this is required field")):
    data = get_all()
    if id not in data:
        raise HTTPException(status_code=404, detail="Student not found")

    return data[id]

'''
Query parameter:-
? -> after this the query is peresent in form of key value pair
'''
@app.get('/filter')
def filter_student(course:str=Query(None)):
    data = get_all()
    if course is None:
        return data
    filtered={}
    for student_id,info in data.items():
        if info["course"].lower()==course.lower():
            filtered[student_id]=info
    return filtered

SORT_FIELDS = ["marks","age","name"]
SORT_ORDER = ["asc","desc"]
@app.get("/sort")
def sort_students(sort_by:str=Query(None),order:str=Query(None)):
    if sort_by not in SORT_FIELDS:
        raise HTTPException(status_code=404,detail="invalid sort")
    if order not in SORT_ORDER:
        raise HTTPException(status_code=404,detail="invalid order")
    
    data = get_all()

    # step 1 - turn dictionary into a list
    student = []
    for student_id,info in data.items():
        info["id"] = student_id
        student.append(info)

    #step 2 - sort list by choosen field
    reverse = (order=='desc')
    sorted_students = sorted(student,key=lambda s:s[sort_by],reverse=reverse)
    
    return sorted_students

''' pagination - which page oyu want how many students(limit)'''
@app.get("/paginate")
def paginate_student(page:int=Query(1,ge=1,description="cant be negative"),limit:int=Query(1,ge=1,description="cant be negative")):
    data = get_all()
    # turn the dictionary into list with student id
    student = []
    for student_id,info in data.items():
        info["id"] = student_id
        student.append(info)
    start = (page-1) * limit
    end = start+limit
    page_student = student[start:end]
    total_students = len(student)

    return {
        "page":page,
        "limit":limit,
        "total_students":total_students
    }


"""
REQUEST BODY

POST -> data comes in the BODY (a JSON Object sent with the request)


When a function argument is a Pydantic Model, FastAPI reads it from the body
and validates automatically, Bad Data -> 422
"""
class Student(BaseModel):
    id: str = Field(..., examples=["S001"])
    name: str = Field(..., min_length=2, max_length=50)
    age: int = Field(..., gt=0, le=100)
    course: str = Field(..., max_length=50)
    marks: int = Field(..., ge=0, le=100)
    email: EmailStr

    @field_validator("name")
    @classmethod
    def check_name(cls, value):
        if not value.replace(" ", "").isalpha():
            raise ValueError("Name must contain only letters and spaces")
        return value.title()

    @computed_field
    @property
    def grade(self) -> str:
        if self.marks >= 90:
            return "A+"
        elif self.marks >= 80:
            return "A"
        elif self.marks >= 70:
            return "B"
        elif self.marks >= 60:
            return "C"
        return "F"

@app.post('/create',status_code=201)
def create_student(student:Student):
    data=get_all()
    if student.id in data:
        raise HTTPException(
            status_code=400,
            detail=f"Student with Id '{student.id}' already exists"
        )
    data[student.id] = student.model_dump(exclude={"id","grade"})
    save_data(data)
    return {"messge":"student creates Successfully","student":student}


class StudentUpdate(BaseModel):
    name    : str | None = Field(None, min_length=2, max_length=50)
    age     : int | None = Field(None, gt=0, lt=100)
    course  : str | None = Field(None, max_length=50)
    marks   : int | None = Field(None, ge=0, le=100)
    email   : EmailStr | None = None


@app.put("/update/{studen_id}")
def update_student(student_update : StudentUpdate,
    student_id : str = Path(..., description="The Id of the student", examples=["S001"])):
    data = get_all()

    if student_id not in data:
        raise HTTPException(
            status_code=404,
            detail=f"Student with Id '{student_id}' not found"
        )
    
    #STEP1 : The student as it is right now.
    existing = data[student_id]

    #STEP2 : ONLY the fields the client actually sent
    update = student_update.model_dump(exclude_unset=True)
 
    #STEP3: COPY the new value on the top of old one.
    for key, value in update.items():
        existing[key] = value

    #STEP4: Check the final student again
    student = Student(id=student_id, **existing)

    data[student_id] = student.model_dump(exclude=["id", "grade"])
    save_data(data)

    return {"Message": "Student Updated Successfully", "student":student}


@app.delete('/delete/{student_id}')
def delete_student(
    student_id : str = Path(..., description="The Id of the student", examples=["S001"])
):
    data = get_all()

    if student_id not in data:
        raise HTTPException(
            status_code=404,
            detail=f"Student with id '{student_id}' not found"
        )

    del data[student_id]
    save_data(data)

    return {"message": f"Student '{student_id}' deleted successfully"}