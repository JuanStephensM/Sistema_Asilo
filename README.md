# Sistema de Gestión para un Asilo de Ancianos

## Descripción

Sistema web desarrollado para facilitar la administración
de residentes, medicamentos, visitas, inventario y donaciones
de un asilo de ancianos.

## Funcionalidades

- Inicio y cierre de sesión.
- Gestión de residentes.
- Gestión de medicamentos.
- Gestión de visitas.
- Gestión de inventario.
- Gestión de donaciones.
- Administración de usuarios y permisos.
- Panel principal con indicadores.

## Tecnologías utilizadas

- Python
- Flask
- SQLite
- HTML
- CSS
- Git y GitHub
- Visual Studio Code

## Metodología

Se utilizó Kanban para organizar las actividades,
visualizar el progreso y controlar el trabajo en curso
mediante Trello.

## Instalación

Clonar el repositorio:

```bash
git clone https://github.com/JuanStephensM/Sistema_Asilo.git
cd Sistema_Asilo
```

Crear el entorno virtual:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

Instalar las dependencias:

```bash
python -m pip install -r requirements.txt
```

Ejecutar el sistema:

```bash
python app.py
```

En el primer inicio se solicitará establecer la contraseña
del administrador.

Abrir en el navegador:

http://127.0.0.1:5000

## Roles del sistema

- Administrador: acceso a todos los módulos.
- Empleado: acceso a los módulos operativos,
  excepto la administración de usuarios.

## Integrantes

- Stephens Moreno Juan Antonio
- Rubio Espinoza Jaciel
- Cortez Hernandez Christian Armando
- Valencia Luna Jesus Alfredo




