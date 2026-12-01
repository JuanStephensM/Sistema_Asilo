
from flask import Flask, render_template, request, redirect, session
from database.conexion import conectar, crear_tablas
from werkzeug.security import generate_password_hash, check_password_hash
import secrets

app = Flask(__name__)
app.secret_key = secrets.token_hex(32)


def crear_administrador():
    conexion = conectar()

    usuario = conexion.execute(
        "SELECT * FROM usuarios WHERE usuario = ?",
        ("admin",)
    ).fetchone()

    if usuario is None:
        contrasena = input("Crea la contraseña del administrador: ")

        conexion.execute(
            "INSERT INTO usuarios (usuario, contrasena, rol) VALUES (?, ?, ?)",
            ("admin", generate_password_hash(contrasena), "Administrador")
        )

        conexion.commit()

    conexion.close()

@app.route("/")
def inicio():
    if "usuario" not in session:
        return redirect("/login")

    conexion = conectar()

    total_residentes = conexion.execute(
        "SELECT COUNT(*) FROM residentes"
    ).fetchone()[0]

    conexion.close()

    return render_template(
        "index.html",
        total_residentes=total_residentes
    )

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":

        usuario = request.form["usuario"]
        contrasena = request.form["contrasena"]

        conexion = conectar()

        resultado = conexion.execute(
            "SELECT * FROM usuarios WHERE usuario = ?",
            (usuario,)
        ).fetchone()

        conexion.close()

        if resultado and check_password_hash(resultado["contrasena"], contrasena):
            session["usuario"] = resultado["usuario"]
            session["rol"] = resultado["rol"]

            return redirect("/")

        return render_template(
            "login.html",
            error="Usuario o contraseña incorrectos"
        )

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


@app.route("/residentes")
def residentes():
    if "usuario" not in session:
        return redirect("/login")

    conexion = conectar()

    datos = conexion.execute(
        "SELECT * FROM residentes ORDER BY id"
    ).fetchall()

    conexion.close()

    return render_template("residentes.html", residentes=datos)

@app.route("/residentes/registrar", methods=["GET", "POST"])
def registrar_residente():
    if "usuario" not in session:
        return redirect("/login")

    if request.method == "POST":

        nombre = request.form["nombre"].strip()
        edad = request.form["edad"]
        sexo = request.form["sexo"]
        fecha_ingreso = request.form["fecha_ingreso"]
        estado_salud = request.form["estado_salud"]

        if not nombre or not edad.isdigit() or not fecha_ingreso:
            return render_template(
                "registrar_residente.html",
                error="Completa correctamente los datos"
            )

        edad = int(edad)

        if edad < 18 or edad > 120:
            return render_template(
                "registrar_residente.html",
                error="La edad debe estar entre 18 y 120 años"
            )

        if sexo not in ["Masculino", "Femenino", "Otro"]:
            return render_template(
                "registrar_residente.html",
                error="Selecciona una opción válida"
            )

        conexion = conectar()

        conexion.execute("""
            INSERT INTO residentes
            (nombre, edad, sexo, fecha_ingreso, estado_salud)
            VALUES (?, ?, ?, ?, ?)
        """, (nombre, edad, sexo, fecha_ingreso, estado_salud))

        conexion.commit()
        conexion.close()

        return redirect("/residentes")

    return render_template("registrar_residente.html")


@app.route("/residentes/editar/<int:id>", methods=["GET", "POST"])
def editar_residente(id):
    if "usuario" not in session:
        return redirect("/login")

    conexion = conectar()

    residente = conexion.execute(
        "SELECT * FROM residentes WHERE id = ?", (id,)
    ).fetchone()

    if residente is None:
        conexion.close()
        return redirect("/residentes")

    if request.method == "POST":

        nombre = request.form["nombre"].strip()
        edad = request.form["edad"]
        sexo = request.form["sexo"]
        fecha_ingreso = request.form["fecha_ingreso"]
        estado_salud = request.form["estado_salud"]

        if (not nombre or not edad.isdigit()
                or not fecha_ingreso
                or sexo not in ["Masculino", "Femenino", "Otro"]):

            conexion.close()

            return render_template(
                "editar_residente.html",
                residente=residente,
                error="Completa correctamente los datos"
            )

        edad = int(edad)

        if edad < 18 or edad > 120:
            conexion.close()

            return render_template(
                "editar_residente.html",
                residente=residente,
                error="La edad debe estar entre 18 y 120 años"
            )

        conexion.execute("""
            UPDATE residentes
            SET nombre = ?, edad = ?, sexo = ?,
                fecha_ingreso = ?, estado_salud = ?
            WHERE id = ?
        """, (nombre, edad, sexo, fecha_ingreso, estado_salud, id))

        conexion.commit()
        conexion.close()

        return redirect("/residentes")

    conexion.close()

    return render_template(
        "editar_residente.html",
        residente=residente
    )

@app.route("/residentes/eliminar/<int:id>", methods=["POST"])
def eliminar_residente(id):
    if "usuario" not in session:
        return redirect("/login")

    conexion = conectar()

    medicamentos = conexion.execute(
        "SELECT COUNT(*) FROM medicamentos WHERE residente_id = ?",
        (id,)
    ).fetchone()[0]

    visitas = conexion.execute(
        "SELECT COUNT(*) FROM visitas WHERE residente_id = ?",
        (id,)
    ).fetchone()[0]

    if medicamentos > 0 or visitas > 0:

        datos = conexion.execute(
            "SELECT * FROM residentes ORDER BY id"
        ).fetchall()

        conexion.close()

        return render_template(
            "residentes.html",
            residentes=datos,
            error="No se puede eliminar un residente con registros asociados"
        )

    conexion.execute(
        "DELETE FROM residentes WHERE id = ?", (id,)
    )

    conexion.commit()
    conexion.close()

    return redirect("/residentes")

if __name__ == "__main__":
    crear_tablas()
    crear_administrador()
    app.run(debug=True, use_reloader=False)
