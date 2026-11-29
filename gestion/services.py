import math
from datetime import timedelta

import numpy as np
from django.db.models import Count

from .models import Practicante, Disponibilidad


# ==========================================
# UNIDAD 1: FUNCIONES POLINÓMICAS
# ==========================================

def calcular_capacidad(practicantes, cupos_por_practicante=8):
    if practicantes < 0 or cupos_por_practicante < 0:
        raise ValueError("Los valores no pueden ser negativos.")

    return practicantes * cupos_por_practicante


# ==========================================
# UNIDAD 2: FUNCIÓN EXPONENCIAL
# ==========================================

def proyectar_demanda(demanda_inicial, tasa, semanas):
    if demanda_inicial < 0 or tasa < 0 or semanas < 0:
        raise ValueError("Los valores no pueden ser negativos.")

    return demanda_inicial * (1 + tasa) ** semanas


# ==========================================
# UNIDAD 2: FUNCIÓN LOGARÍTMICA
# ==========================================

def calcular_saturacion(demanda_inicial, tasa, capacidad):
    if demanda_inicial < 0 or tasa < 0 or capacidad < 0:
        raise ValueError("Los valores no pueden ser negativos.")

    if demanda_inicial >= capacidad and demanda_inicial > 0:
        return 0.0

    if demanda_inicial == 0 or tasa == 0:
        return None

    return (
        math.log(capacidad / demanda_inicial)
        / math.log1p(tasa)
    )


# ==========================================
# UNIDAD 4: SUCESIONES
# ==========================================

def generar_sucesion(demanda_inicial, tasa, semanas):
    if demanda_inicial < 0 or tasa < 0 or semanas < 0:
        raise ValueError("Los valores no pueden ser negativos.")

    return [
        proyectar_demanda(demanda_inicial, tasa, t)
        for t in range(semanas)
    ]


# ==========================================
# UNIDAD 4: MATRICES
# ==========================================

def generar_matriz(semana):
    if semana.weekday() != 0:
        raise ValueError("La semana debe comenzar un lunes.")

    practicantes = list(
        Practicante.objects.filter(
            activo=True,
            institucion__activo=True
        ).order_by("id")
    )

    matriz = np.zeros(
        (len(practicantes), 5),
        dtype=int
    )

    ultimo_dia = semana + timedelta(days=4)

    registros = (
        Disponibilidad.objects.filter(
            practicante__in=practicantes,
            fecha__range=(semana, ultimo_dia)
        )
        .order_by()
        .values("practicante_id", "fecha")
        .annotate(total=Count("id"))
    )

    posiciones = {
        practicante.id: i
        for i, practicante in enumerate(practicantes)
    }

    for registro in registros:
        fila = posiciones[registro["practicante_id"]]
        columna = registro["fecha"].weekday()

        matriz[fila, columna] = registro["total"]

    return practicantes, matriz


# ==========================================
# UNIDAD 4: VECTORES
# ==========================================

def calcular_vector_diario(matriz):
    vector_unos = np.ones(matriz.shape[0], dtype=int)

    return vector_unos @ matriz


# ==========================================
# UNIDAD 4: SUMATORIAS
# ==========================================

def calcular_cupos_totales(matriz):
    return int(np.sum(matriz))


# ==========================================
# INDICADORES COMPLEMENTARIOS
# ==========================================

def calcular_pendientes(solicitudes, capacidad):
    if solicitudes < 0 or capacidad < 0:
        raise ValueError("Los valores no pueden ser negativos.")

    return max(0, solicitudes - capacidad)


def calcular_cobertura(solicitudes, capacidad):
    if solicitudes < 0 or capacidad < 0:
        raise ValueError("Los valores no pueden ser negativos.")

    if solicitudes == 0:
        return None

    asignables = min(solicitudes, capacidad)

    return (asignables / solicitudes) * 100


from django.db import transaction
from django.core.exceptions import ValidationError

from .models import Solicitud


@transaction.atomic
def asignar_solicitud(solicitud_id):

    solicitud = Solicitud.objects.select_for_update().get(
        pk=solicitud_id
    )

    if solicitud.estado != Solicitud.Estado.PENDIENTE:
        raise ValidationError(
            "La solicitud no está pendiente."
        )

    ultimo_dia = solicitud.semana + timedelta(days=4)

    cupo = (
        Disponibilidad.objects.filter(
            fecha__range=(solicitud.semana, ultimo_dia),
            practicante__activo=True,
            practicante__institucion__activo=True
        )
        .exclude(
            solicitudes__estado=Solicitud.Estado.ASIGNADA
        )
        .order_by("fecha", "hora_inicio", "id")
        .first()
    )

    if cupo is None:
        raise ValidationError(
            "No existen cupos disponibles para esta semana."
        )

    solicitud.disponibilidad = cupo
    solicitud.estado = Solicitud.Estado.ASIGNADA

    solicitud.full_clean()
    solicitud.save()

    return solicitud


@transaction.atomic
def cancelar_solicitud(solicitud_id):

    solicitud = Solicitud.objects.select_for_update().get(
        pk=solicitud_id
    )

    if solicitud.estado == Solicitud.Estado.CANCELADA:
        raise ValidationError(
            "La solicitud ya fue cancelada."
        )

    solicitud.estado = Solicitud.Estado.CANCELADA
    solicitud.disponibilidad = None

    solicitud.full_clean()
    solicitud.save()

    return solicitud