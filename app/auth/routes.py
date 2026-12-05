# CREACION DE RUTAS.

from flask import render_template, request, redirect, url_for,flash

# Importamos la libreria flask_login, importamos algunas funciones especificas: 
    # login_user, libreria que se encarga de mantener el estado de login, 
    # logout_user, para que salga el usuario, 
    # login_required, para la proteccion. 
from flask_login import login_user, logout_user, login_required

from app.extensions import db, bcrypt # Importamos objetos que utilizaremos.

from app.models import Usuario # Importamos el modelo Usuario.

from app.auth import auth_bp # importamos el blueprint "auth_bp".

# /auth/register
@auth_bp.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        username= request.form["username"]
        password = request.form["password"]
    
        user = Usuario.query.filter_by(username=username).first()
        
        if user:
            flash("El nombre de usuario ya existe ","danger")                                    
            return redirect(url_for("auth.register"))
    
        hashed_password = bcrypt.generate_password_hash(password).decode("utf-8")

        user = Usuario(username=username, password= hashed_password, estado_usuario=1)
        
        db.session.add(user)
        db.session.commit()
        
        flash("Usuario registrado correctamente", "success")
        return redirect(url_for("auth.login"))
        
    return render_template('auth/register.html')



@auth_bp.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
    
        user = Usuario.query.filter_by(username=username).first()
        
        # Verificamos si los datos ingresados son los corectos.
        if user and bcrypt.check_password_hash(user.password,password):
            if user.estado_usuario != 1:
                flash("Tu usuario esta inactivo. Contacta al administrador.","warning")
                return redirect(url_for("auth.login"))
            
            login_user(user)
            flash("Usuario logueado","success")
            return redirect(url_for("main.dashboard"))
        
        else:
            flash("Usuario o contraseña incorrecta","danger")
    
    
    return render_template('auth/login.html')

@auth_bp.route("/logout")
@login_required # Protegemos la ruta.
def logout():
    logout_user()
    return redirect(url_for("main.index"))