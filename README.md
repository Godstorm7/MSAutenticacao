Auth microservice (Flask)

Quick start

1) Create a virtualenv :
   python -m venv .venv
   .venv\Scripts\activate   

2) Install dependencies:
   python -m pip install -r requirements.txt

3) Initialize the database:
   python app.py --init-db

4) Run the app (development):
   python app.py

Endpoints
- POST api/v1/auth/signup -> criar novo user


```
User:
{   
"email": String,  
"doc-number": String,  
"password": String,  
"username": String,   
"full-name": String,   
"loggedin": Boolean,   
"created-at": Date,  
"updated-at": Date  
}
```
```
Token {  
"token": String,  
"created-at": Date  
}
```

- POST api/v1/auth/login  return token -> fazer login do user

```
Login
{  
"login": email,  
"password": password  
}
```


- POST api/v1/auth/recuperar-senha return token -> recuperar senha do user

```
Recuperar Senha 
{   
“document”: document,   
“email”: email,   
“new_password”: new_password  
}
```

- POST api/v1/auth/logout -> fazer logout do user
- GET api/v1/auth/me -> Retornar user info