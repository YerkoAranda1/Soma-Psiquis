from datetime import date, timedelta

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.http import Http404
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import (
    Institucion,
    Practicante,
    Disponibilidad,
    Solicitud
)

from .forms import (
    InstitucionForm,
    PracticanteForm,
    DisponibilidadForm,
    SolicitudForm,
    ProyeccionForm
)

from .services import (
    asignar_solicitud,
    cancelar_solicitud,
    calcular_capacidad,
    calcular_saturacion,
    generar_sucesion,
    generar_matriz,
    calcular_vector_diario,
    calcular_cupos_totales,
    calcular_pendientes,
    calcular_cobertura
)


def obtener_semana(request):

    hoy = timezone.localdate()

    lunes = hoy - timedelta(days=hoy.weekday())

    if hoy.weekday() >= 5:
        lunes += timedelta(days=7)

    valor = request.GET.get("semana")

    if valor:
        try:
            semana = date.fromisoformat(valor)

            if semana.weekday() == 0:
                return semana

        except ValueError:
            pass

        messages.warning(
            request,
            "Debes seleccionar una fecha que sea lunes."
        )

    return lunes


def redirigir_semana(nombre, semana):

    url = reverse(nombre)

    return redirect(
        f"{url}?semana={semana.isoformat()}"
    )


# ==========================================
# DASHBOARD
# ==========================================

def dashboard(request):

    semana = obtener_semana(request)

    practicantes, matriz = generar_matriz(semana)

    capacidad = calcular_cupos_totales(matriz)

    solicitudes = Solicitud.objects.filter(
        semana=semana
    ).exclude(
        estado=Solicitud.Estado.CANCELADA
    )

    total = solicitudes.count()

    asignadas = solicitudes.filter(
        estado=Solicitud.Estado.ASIGNADA
    ).count()

    pendientes = solicitudes.filter(
        estado=Solicitud.Estado.PENDIENTE
    ).count()

    cupos_libres = Disponibilidad.objects.filter(
        fecha__range=(
            semana,
            semana + timedelta(days=4)
        ),
        practicante__activo=True,
        practicante__institucion__activo=True
    ).exclude(
        solicitudes__estado=Solicitud.Estado.ASIGNADA
    ).count()

    context = {
        "pagina": "dashboard",
        "semana": semana,
        "total_solicitudes": total,
        "total_practicantes": len(practicantes),
        "capacidad": capacidad,
        "asignadas": asignadas,
        "pendientes": pendientes,
        "cupos_libres": cupos_libres,
        "deficit": calcular_pendientes(total, capacidad),
        "cobertura": calcular_cobertura(total, capacidad),
        "cobertura_real": calcular_cobertura(total, asignadas)
    }

    return render(request, "gestion/temporal.html", context)


# ==========================================
# REGISTRO Y CONSULTA DE DATOS
# ==========================================

def registros(request, tipo):

    semana = obtener_semana(request)

    configuracion = {
        "instituciones": (Institucion, InstitucionForm),
        "practicantes": (Practicante, PracticanteForm),
        "disponibilidad": (
            Disponibilidad,
            DisponibilidadForm
        ),
        "solicitudes": (Solicitud, SolicitudForm)
    }

    if tipo not in configuracion:
        raise Http404()

    modelo, formulario = configuracion[tipo]

    objetos = modelo.objects.all()

    if tipo == "solicitudes":
        objetos = objetos.filter(semana=semana)

    elif tipo == "disponibilidad":
        objetos = objetos.filter(
            fecha__range=(
                semana,
                semana + timedelta(days=4)
            )
        )

    inicial = {}

    if tipo == "solicitudes":
        inicial["semana"] = semana

    if tipo == "disponibilidad":
        inicial["fecha"] = semana

    if request.method == "POST":

        form = formulario(request.POST)

        if form.is_valid():

            objeto = form.save()

            messages.success(
                request,
                "Registro creado correctamente."
            )

            if tipo == "solicitudes":
                semana = objeto.semana

            elif tipo == "disponibilidad":
                semana = objeto.fecha - timedelta(
                    days=objeto.fecha.weekday()
                )

            return redirigir_semana(
                f"gestion:{tipo}",
                semana
            )

    else:
        form = formulario(initial=inicial)

    context = {
        "pagina": "registros",
        "tipo": tipo,
        "semana": semana,
        "objetos": objetos,
        "form": form
    }

    return render(request, "gestion/temporal.html", context)


# ==========================================
# ASIGNAR Y CANCELAR SOLICITUDES
# ==========================================

@require_POST
def asignar(request, pk):

    solicitud = get_object_or_404(Solicitud, pk=pk)

    try:
        asignar_solicitud(pk)

        messages.success(
            request,
            "Cupo asignado correctamente."
        )

    except ValidationError as error:

        messages.error(
            request,
            " ".join(error.messages)
        )

    except IntegrityError:

        messages.error(
            request,
            "No fue posible asignar el cupo."
        )

    return redirigir_semana(
        "gestion:solicitudes",
        solicitud.semana
    )


@require_POST
def cancelar(request, pk):

    solicitud = get_object_or_404(Solicitud, pk=pk)

    try:
        cancelar_solicitud(pk)

        messages.success(
            request,
            "Solicitud cancelada correctamente."
        )

    except ValidationError as error:

        messages.error(
            request,
            " ".join(error.messages)
        )

    return redirigir_semana(
        "gestion:solicitudes",
        solicitud.semana
    )


# ==========================================
# MÓDULO MATEMÁTICO
# ==========================================

def matematicas(request):

    semana = obtener_semana(request)

    practicantes, matriz = generar_matriz(semana)

    vector = calcular_vector_diario(matriz)

    capacidad = calcular_cupos_totales(matriz)

    inicial = {
        "demanda_inicial": 20,
        "tasa": 10,
        "semanas": 8,
        "practicantes": 3,
        "cupos_por_practicante": 8
    }

    form = ProyeccionForm(
        request.GET if "demanda_inicial" in request.GET else None,
        initial=inicial
    )

    if form.is_bound and form.is_valid():
        datos = form.cleaned_data
    else:
        datos = inicial

    tasa = datos["tasa"] / 100

    capacidad_teorica = calcular_capacidad(
        datos["practicantes"],
        datos["cupos_por_practicante"]
    )

    sucesion = generar_sucesion(
        datos["demanda_inicial"],
        tasa,
        datos["semanas"] + 1
    )

    saturacion = calcular_saturacion(
        datos["demanda_inicial"],
        tasa,
        capacidad
    )

    filas_matriz = [
        {
            "nombre": practicante.nombre,
            "cupos": fila.tolist(),
            "total": int(fila.sum())
        }
        for practicante, fila in zip(
            practicantes, matriz
        )
    ]

    context = {
        "pagina": "matematicas",
        "semana": semana,
        "form": form,
        "datos": datos,
        "matriz": matriz.tolist(),
        "filas_matriz": filas_matriz,
        "vector": vector.tolist(),
        "dimension": f"{matriz.shape[0]} x 5",
        "capacidad": capacidad,
        "capacidad_teorica": capacidad_teorica,
        "sucesion": sucesion,
        "saturacion": saturacion,
        "grafico": {
            "semanas": list(range(len(sucesion))),
            "demanda": [
                round(valor, 2)
                for valor in sucesion
            ],
            "capacidad": [capacidad] * len(sucesion)
        }
    }

    return render(request, "gestion/temporal.html", context)