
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

    total_medicamentos = conexion.execute(
        "SELECT COUNT(*) FROM medicamentos"
    ).fetchone()[0]

    total_visitas = conexion.execute(
        "SELECT COUNT(*) FROM visitas"
    ).fetchone()[0]

    total_productos = conexion.execute(
        "SELECT COUNT(*) FROM inventario"
    ).fetchone()[0]

    total_donaciones = conexion.execute(
        "SELECT COUNT(*) FROM donaciones"
    ).fetchone()[0]

    conexion.close()

    return render_template(
        "index.html",
        total_residentes=total_residentes,
        total_medicamentos=total_medicamentos,
        total_visitas=total_visitas,
        total_productos=total_productos,
        total_donaciones=total_donaciones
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
            session.clear()
            session["usuario_id"] = resultado["id"]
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


@app.route("/medicamentos")
def medicamentos():
    if "usuario" not in session:
        return redirect("/login")

    conexion = conectar()

    datos = conexion.execute("""
        SELECT medicamentos.*, residentes.nombre AS residente
        FROM medicamentos
        INNER JOIN residentes
        ON medicamentos.residente_id = residentes.id
        ORDER BY medicamentos.id
    """).fetchall()

    conexion.close()

    return render_template(
        "medicamentos.html",
        medicamentos=datos
    )


@app.route("/medicamentos/registrar", methods=["GET", "POST"])
def registrar_medicamento():
    if "usuario" not in session:
        return redirect("/login")

    conexion = conectar()

    residentes = conexion.execute(
        "SELECT * FROM residentes ORDER BY nombre"
    ).fetchall()

    if request.method == "POST":

        residente_id = request.form["residente_id"]
        nombre = request.form["nombre"].strip()
        dosis = request.form["dosis"].strip()
        horario = request.form["horario"]

        residente = conexion.execute(
            "SELECT id FROM residentes WHERE id = ?",
            (residente_id,)
        ).fetchone()

        if not residente or not nombre or not dosis or not horario:
            conexion.close()

            return render_template(
                "registrar_medicamento.html",
                residentes=residentes,
                error="Completa correctamente todos los campos"
            )

        conexion.execute("""
            INSERT INTO medicamentos
            (residente_id, nombre, dosis, horario)
            VALUES (?, ?, ?, ?)
        """, (residente_id, nombre, dosis, horario))

        conexion.commit()
        conexion.close()

        return redirect("/medicamentos")

    conexion.close()

    return render_template(
        "registrar_medicamento.html",
        residentes=residentes
    )


@app.route("/medicamentos/editar/<int:id>", methods=["GET", "POST"])
def editar_medicamento(id):
    if "usuario" not in session:
        return redirect("/login")

    conexion = conectar()

    medicamento = conexion.execute(
        "SELECT * FROM medicamentos WHERE id = ?",
        (id,)
    ).fetchone()

    if medicamento is None:
        conexion.close()
        return redirect("/medicamentos")

    residentes = conexion.execute(
        "SELECT * FROM residentes ORDER BY nombre"
    ).fetchall()

    if request.method == "POST":

        residente_id = request.form["residente_id"]
        nombre = request.form["nombre"].strip()
        dosis = request.form["dosis"].strip()
        horario = request.form["horario"]

        residente = conexion.execute(
            "SELECT id FROM residentes WHERE id = ?",
            (residente_id,)
        ).fetchone()

        if not residente or not nombre or not dosis or not horario:
            conexion.close()

            return render_template(
                "editar_medicamento.html",
                medicamento=medicamento,
                residentes=residentes,
                error="Completa correctamente todos los campos"
            )

        conexion.execute("""
            UPDATE medicamentos
            SET residente_id = ?, nombre = ?,
                dosis = ?, horario = ?
            WHERE id = ?
        """, (residente_id, nombre, dosis, horario, id))

        conexion.commit()
        conexion.close()

        return redirect("/medicamentos")

    conexion.close()

    return render_template(
        "editar_medicamento.html",
        medicamento=medicamento,
        residentes=residentes
    )

@app.route("/medicamentos/eliminar/<int:id>", methods=["POST"])
def eliminar_medicamento(id):
    if "usuario" not in session:
        return redirect("/login")

    conexion = conectar()

    conexion.execute(
        "DELETE FROM medicamentos WHERE id = ?",
        (id,)
    )

    conexion.commit()
    conexion.close()

    return redirect("/medicamentos")


@app.route("/visitas")
def visitas():
    if "usuario" not in session:
        return redirect("/login")

    conexion = conectar()

    datos = conexion.execute("""
        SELECT visitas.*, residentes.nombre AS residente
        FROM visitas
        INNER JOIN residentes
        ON visitas.residente_id = residentes.id
        ORDER BY visitas.id
    """).fetchall()

    conexion.close()

    return render_template("visitas.html", visitas=datos)


@app.route("/visitas/registrar", methods=["GET", "POST"])
def registrar_visita():
    if "usuario" not in session:
        return redirect("/login")

    conexion = conectar()

    residentes = conexion.execute(
        "SELECT * FROM residentes ORDER BY nombre"
    ).fetchall()

    if request.method == "POST":

        residente_id = request.form["residente_id"]
        visitante = request.form["visitante"].strip()
        fecha = request.form["fecha"]
        parentesco = request.form["parentesco"].strip()

        residente = conexion.execute(
            "SELECT id FROM residentes WHERE id = ?",
            (residente_id,)
        ).fetchone()

        if not residente or not visitante or not fecha or not parentesco:
            conexion.close()

            return render_template(
                "registrar_visita.html",
                residentes=residentes,
                error="Completa correctamente todos los campos"
            )

        conexion.execute("""
            INSERT INTO visitas
            (residente_id, visitante, fecha, parentesco)
            VALUES (?, ?, ?, ?)
        """, (residente_id, visitante, fecha, parentesco))

        conexion.commit()
        conexion.close()

        return redirect("/visitas")

    conexion.close()

    return render_template(
        "registrar_visita.html",
        residentes=residentes
    )


@app.route("/visitas/editar/<int:id>", methods=["GET", "POST"])
def editar_visita(id):
    if "usuario" not in session:
        return redirect("/login")

    conexion = conectar()

    visita = conexion.execute(
        "SELECT * FROM visitas WHERE id = ?",
        (id,)
    ).fetchone()

    if visita is None:
        conexion.close()
        return redirect("/visitas")

    residentes = conexion.execute(
        "SELECT * FROM residentes ORDER BY nombre"
    ).fetchall()

    if request.method == "POST":

        residente_id = request.form["residente_id"]
        visitante = request.form["visitante"].strip()
        fecha = request.form["fecha"]
        parentesco = request.form["parentesco"].strip()

        residente = conexion.execute(
            "SELECT id FROM residentes WHERE id = ?",
            (residente_id,)
        ).fetchone()

        if not residente or not visitante or not fecha or not parentesco:
            conexion.close()

            return render_template(
                "editar_visita.html",
                visita=visita,
                residentes=residentes,
                error="Completa correctamente todos los campos"
            )

        conexion.execute("""
            UPDATE visitas
            SET residente_id = ?, visitante = ?,
                fecha = ?, parentesco = ?
            WHERE id = ?
        """, (residente_id, visitante, fecha, parentesco, id))

        conexion.commit()
        conexion.close()

        return redirect("/visitas")

    conexion.close()

    return render_template(
        "editar_visita.html",
        visita=visita,
        residentes=residentes
    )

@app.route("/visitas/eliminar/<int:id>", methods=["POST"])
def eliminar_visita(id):
    if "usuario" not in session:
        return redirect("/login")

    conexion = conectar()

    conexion.execute(
        "DELETE FROM visitas WHERE id = ?",
        (id,)
    )

    conexion.commit()
    conexion.close()

    return redirect("/visitas")


@app.route("/inventario")
def inventario():
    if "usuario" not in session:
        return redirect("/login")

    conexion = conectar()

    datos = conexion.execute(
        "SELECT * FROM inventario ORDER BY id"
    ).fetchall()

    conexion.close()

    return render_template("inventario.html", productos=datos)


@app.route("/inventario/registrar", methods=["GET", "POST"])
def registrar_producto():
    if "usuario" not in session:
        return redirect("/login")

    if request.method == "POST":

        producto = request.form["producto"].strip()
        cantidad = request.form["cantidad"]
        categoria = request.form["categoria"]

        categorias = ["Alimentos", "Higiene", "Limpieza",
                      "Material médico", "Ropa", "Otros"]

        if not producto or not cantidad.isdecimal() or categoria not in categorias:
            return render_template(
                "registrar_producto.html",
                error="Completa correctamente todos los campos"
            )

        cantidad = int(cantidad)

        conexion = conectar()

        conexion.execute("""
            INSERT INTO inventario (producto, cantidad, categoria)
            VALUES (?, ?, ?)
        """, (producto, cantidad, categoria))

        conexion.commit()
        conexion.close()

        return redirect("/inventario")

    return render_template("registrar_producto.html")


@app.route("/inventario/editar/<int:id>", methods=["GET", "POST"])
def editar_producto(id):
    if "usuario" not in session:
        return redirect("/login")

    conexion = conectar()

    producto = conexion.execute(
        "SELECT * FROM inventario WHERE id = ?", (id,)
    ).fetchone()

    if producto is None:
        conexion.close()
        return redirect("/inventario")

    if request.method == "POST":

        nombre = request.form["producto"].strip()
        cantidad = request.form["cantidad"]
        categoria = request.form["categoria"]

        categorias = ["Alimentos", "Higiene", "Limpieza",
                      "Material médico", "Ropa", "Otros"]

        if not nombre or not cantidad.isdecimal() or categoria not in categorias:
            conexion.close()

            return render_template(
                "editar_producto.html",
                producto=producto,
                error="Completa correctamente todos los campos"
            )

        cantidad = int(cantidad)

        conexion.execute("""
            UPDATE inventario
            SET producto = ?, cantidad = ?, categoria = ?
            WHERE id = ?
        """, (nombre, cantidad, categoria, id))

        conexion.commit()
        conexion.close()

        return redirect("/inventario")

    conexion.close()

    return render_template(
        "editar_producto.html",
        producto=producto
    )


@app.route("/inventario/eliminar/<int:id>", methods=["POST"])
def eliminar_producto(id):
    if "usuario" not in session:
        return redirect("/login")

    conexion = conectar()

    conexion.execute(
        "DELETE FROM inventario WHERE id = ?", (id,)
    )

    conexion.commit()
    conexion.close()

    return redirect("/inventario")


@app.route("/donaciones")
def donaciones():
    if "usuario" not in session:
        return redirect("/login")

    conexion = conectar()

    datos = conexion.execute(
        "SELECT * FROM donaciones ORDER BY id"
    ).fetchall()

    conexion.close()

    return render_template("donaciones.html", donaciones=datos)


@app.route("/donaciones/registrar", methods=["GET", "POST"])
def registrar_donacion():
    if "usuario" not in session:
        return redirect("/login")

    if request.method == "POST":

        donante = request.form["donante"].strip()
        descripcion = request.form["descripcion"].strip()
        fecha = request.form["fecha"]

        if not donante or not descripcion or not fecha:
            return render_template(
                "registrar_donacion.html",
                error="Completa correctamente todos los campos"
            )

        conexion = conectar()

        conexion.execute("""
            INSERT INTO donaciones (donante, descripcion, fecha)
            VALUES (?, ?, ?)
        """, (donante, descripcion, fecha))

        conexion.commit()
        conexion.close()

        return redirect("/donaciones")

    return render_template("registrar_donacion.html")


@app.route("/donaciones/editar/<int:id>", methods=["GET", "POST"])
def editar_donacion(id):
    if "usuario" not in session:
        return redirect("/login")

    conexion = conectar()

    donacion = conexion.execute(
        "SELECT * FROM donaciones WHERE id = ?", (id,)
    ).fetchone()

    if donacion is None:
        conexion.close()
        return redirect("/donaciones")

    if request.method == "POST":

        donante = request.form["donante"].strip()
        descripcion = request.form["descripcion"].strip()
        fecha = request.form["fecha"]

        if not donante or not descripcion or not fecha:
            conexion.close()

            return render_template(
                "editar_donacion.html",
                donacion=donacion,
                error="Completa correctamente todos los campos"
            )

        conexion.execute("""
            UPDATE donaciones
            SET donante = ?, descripcion = ?, fecha = ?
            WHERE id = ?
        """, (donante, descripcion, fecha, id))

        conexion.commit()
        conexion.close()

        return redirect("/donaciones")

    conexion.close()

    return render_template(
        "editar_donacion.html",
        donacion=donacion
    )


@app.route("/donaciones/eliminar/<int:id>", methods=["POST"])
def eliminar_donacion(id):
    if "usuario" not in session:
        return redirect("/login")

    conexion = conectar()

    conexion.execute(
        "DELETE FROM donaciones WHERE id = ?", (id,)
    )

    conexion.commit()
    conexion.close()

    return redirect("/donaciones")


@app.route("/usuarios")
def usuarios():
    conexion = conectar()

    datos = conexion.execute(
        "SELECT id, usuario, rol FROM usuarios ORDER BY id"
    ).fetchall()

    conexion.close()

    return render_template("usuarios.html", usuarios=datos)


@app.route("/usuarios/registrar", methods=["GET", "POST"])
def registrar_usuario():
    if request.method == "POST":

        usuario = request.form["usuario"].strip()
        contrasena = request.form["contrasena"]
        confirmar = request.form["confirmar_contrasena"]
        rol = request.form["rol"]

        if not usuario or rol not in ["Administrador", "Empleado"]:
            return render_template(
                "registrar_usuario.html",
                error="Completa correctamente todos los campos"
            )

        if len(contrasena) < 8:
            return render_template(
                "registrar_usuario.html",
                error="La contraseña debe tener al menos 8 caracteres"
            )

        if contrasena != confirmar:
            return render_template(
                "registrar_usuario.html",
                error="Las contraseñas no coinciden"
            )

        conexion = conectar()

        existente = conexion.execute(
            "SELECT id FROM usuarios WHERE usuario = ?",
            (usuario,)
        ).fetchone()

        if existente:
            conexion.close()

            return render_template(
                "registrar_usuario.html",
                error="El nombre de usuario ya existe"
            )

        conexion.execute("""
            INSERT INTO usuarios (usuario, contrasena, rol)
            VALUES (?, ?, ?)
        """, (usuario, generate_password_hash(contrasena), rol))

        conexion.commit()
        conexion.close()

        return redirect("/usuarios")

    return render_template("registrar_usuario.html")


@app.route("/usuarios/editar/<int:id>", methods=["GET", "POST"])
def editar_usuario(id):
    conexion = conectar()

    usuario = conexion.execute(
        "SELECT * FROM usuarios WHERE id = ?", (id,)
    ).fetchone()

    if usuario is None:
        conexion.close()
        return redirect("/usuarios")

    if request.method == "POST":

        nombre = request.form["usuario"].strip()
        contrasena = request.form["contrasena"]
        confirmar = request.form["confirmar_contrasena"]
        rol = request.form["rol"]

        error = None

        existente = conexion.execute(
            "SELECT id FROM usuarios WHERE usuario = ? AND id != ?",
            (nombre, id)
        ).fetchone()

        if not nombre or rol not in ["Administrador", "Empleado"]:
            error = "Completa correctamente los campos"

        elif existente:
            error = "El nombre de usuario ya existe"

        elif usuario["usuario"] == "admin" and (
                nombre != "admin" or rol != "Administrador"):
            error = "No puedes cambiar el nombre o rol del administrador principal"

        elif id == session["usuario_id"] and rol != "Administrador":
            error = "No puedes cambiar tu propio rol"

        elif contrasena != confirmar:
            error = "Las contraseñas no coinciden"

        elif contrasena and len(contrasena) < 8:
            error = "La contraseña debe tener al menos 8 caracteres"

        if error:
            conexion.close()

            return render_template(
                "editar_usuario.html",
                usuario=usuario,
                error=error
            )

        if contrasena:
            nueva_contrasena = generate_password_hash(contrasena)
        else:
            nueva_contrasena = usuario["contrasena"]

        conexion.execute("""
            UPDATE usuarios
            SET usuario = ?, contrasena = ?, rol = ?
            WHERE id = ?
        """, (nombre, nueva_contrasena, rol, id))

        conexion.commit()
        conexion.close()

        if id == session["usuario_id"]:
            session["usuario"] = nombre
            session["rol"] = rol

        return redirect("/usuarios")

    conexion.close()

    return render_template(
        "editar_usuario.html",
        usuario=usuario
    )


@app.route("/usuarios/eliminar/<int:id>", methods=["POST"])
def eliminar_usuario(id):
    conexion = conectar()

    usuario = conexion.execute(
        "SELECT id, usuario, rol FROM usuarios WHERE id = ?",
        (id,)
    ).fetchone()

    if usuario is None:
        conexion.close()
        return redirect("/usuarios")

    if id == session["usuario_id"] or usuario["usuario"] == "admin":

        datos = conexion.execute(
            "SELECT id, usuario, rol FROM usuarios ORDER BY id"
        ).fetchall()

        conexion.close()

        return render_template(
            "usuarios.html",
            usuarios=datos,
            error="No se puede eliminar esta cuenta"
        )

    conexion.execute(
        "DELETE FROM usuarios WHERE id = ?", (id,)
    )

    conexion.commit()
    conexion.close()

    return redirect("/usuarios")


@app.before_request
def verificar_permisos():

    if "usuario_id" in session:

        conexion = conectar()

        usuario = conexion.execute(
            "SELECT id, usuario, rol FROM usuarios WHERE id = ?",
            (session["usuario_id"],)
        ).fetchone()

        conexion.close()

        if usuario is None:
            session.clear()
        else:
            session["usuario"] = usuario["usuario"]
            session["rol"] = usuario["rol"]

    elif "usuario" in session:
        session.clear()

    if request.path.startswith("/usuarios"):

        if "usuario" not in session:
            return redirect("/login")

        if session.get("rol") != "Administrador":
            return "No tienes permisos para acceder a esta sección", 403


if __name__ == "__main__":
    crear_tablas()
    crear_administrador()
    app.run(debug=True, use_reloader=False)
