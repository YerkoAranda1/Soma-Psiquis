from datetime import date, time, timedelta

import numpy as np
from django.test import TestCase, SimpleTestCase

from .models import (
    Institucion,
    Practicante,
    Disponibilidad
)

from .services import (
    calcular_capacidad,
    proyectar_demanda,
    calcular_saturacion,
    generar_sucesion,
    generar_matriz,
    calcular_vector_diario,
    calcular_cupos_totales,
    calcular_pendientes,
    calcular_cobertura
)


class FuncionesMatematicasTest(SimpleTestCase):

    def test_funcion_polinomica(self):
        self.assertEqual(
            calcular_capacidad(3, 8), 24
        )

    def test_funcion_exponencial(self):
        self.assertAlmostEqual(
            proyectar_demanda(20, 0.10, 2),
            24.2,
            places=2
        )

    def test_funcion_logaritmica(self):
        self.assertAlmostEqual(
            calcular_saturacion(20, 0.10, 24),
            1.91,
            places=2
        )

    def test_sucesion(self):
        resultado = generar_sucesion(20, 0.10, 3)

        np.testing.assert_allclose(
            resultado,
            [20, 22, 24.2]
        )

    def test_pendientes(self):
        self.assertEqual(
            calcular_pendientes(30, 24), 6
        )

    def test_cobertura(self):
        self.assertEqual(
            calcular_cobertura(30, 24), 80
        )

    def test_valores_negativos(self):
        with self.assertRaises(ValueError):
            calcular_capacidad(-3)

    def test_saturacion_sin_crecimiento(self):
        self.assertIsNone(
            calcular_saturacion(20, 0, 24)
        )

    def test_cobertura_sin_solicitudes(self):
        self.assertIsNone(
            calcular_cobertura(0, 24)
        )


class MatricesTest(TestCase):

    def setUp(self):
        self.semana = date(2026, 11, 30)

        institucion = Institucion.objects.create(
            nombre="Universidad de Prueba"
        )

        datos = [
            [2, 1, 2, 1, 2],
            [2, 2, 2, 2, 2],
            [1, 2, 1, 1, 1]
        ]

        for i, fila in enumerate(datos):
            practicante = Practicante.objects.create(
                nombre=f"Practicante {i + 1}",
                institucion=institucion
            )

            for dia, cupos in enumerate(fila):
                for cupo in range(cupos):
                    Disponibilidad.objects.create(
                        practicante=practicante,
                        fecha=self.semana + timedelta(days=dia),
                        hora_inicio=time(9 + cupo, 0),
                        hora_fin=time(10 + cupo, 0)
                    )

    def test_generar_matriz(self):
        practicantes, matriz = generar_matriz(self.semana)

        esperado = [
            [2, 1, 2, 1, 2],
            [2, 2, 2, 2, 2],
            [1, 2, 1, 1, 1]
        ]

        self.assertEqual(len(practicantes), 3)

        np.testing.assert_array_equal(
            matriz,
            esperado
        )

    def test_vector_diario(self):
        _, matriz = generar_matriz(self.semana)

        resultado = calcular_vector_diario(matriz)

        np.testing.assert_array_equal(
            resultado,
            [5, 5, 5, 4, 5]
        )

    def test_sumatoria(self):
        _, matriz = generar_matriz(self.semana)

        self.assertEqual(
            calcular_cupos_totales(matriz), 24
        )

from django.urls import reverse
from django.core.exceptions import ValidationError

from .models import Solicitud

from .services import (
    asignar_solicitud,
    cancelar_solicitud
)


class BackendTest(TestCase):

    def setUp(self):

        self.semana = date(2026, 11, 30)

        institucion = Institucion.objects.create(
            nombre="Institución Test"
        )

        practicante = Practicante.objects.create(
            nombre="Practicante Test",
            institucion=institucion
        )

        self.cupo = Disponibilidad.objects.create(
            practicante=practicante,
            fecha=self.semana,
            hora_inicio=time(9, 0),
            hora_fin=time(10, 0)
        )

        self.solicitud = Solicitud.objects.create(
            codigo_estudiante="EST-001",
            semana=self.semana
        )

    def test_asignar_solicitud(self):

        resultado = asignar_solicitud(
            self.solicitud.pk
        )

        self.assertEqual(
            resultado.estado,
            Solicitud.Estado.ASIGNADA
        )

        self.assertEqual(
            resultado.disponibilidad,
            self.cupo
        )

    def test_evitar_doble_asignacion(self):

        asignar_solicitud(self.solicitud.pk)

        otra = Solicitud.objects.create(
            codigo_estudiante="EST-002",
            semana=self.semana
        )

        with self.assertRaises(ValidationError):
            asignar_solicitud(otra.pk)

    def test_cancelar_y_liberar_cupo(self):

        asignar_solicitud(self.solicitud.pk)

        resultado = cancelar_solicitud(
            self.solicitud.pk
        )

        self.assertEqual(
            resultado.estado,
            Solicitud.Estado.CANCELADA
        )

        self.assertIsNone(
            resultado.disponibilidad
        )

        otra = Solicitud.objects.create(
            codigo_estudiante="EST-003",
            semana=self.semana
        )

        asignada = asignar_solicitud(otra.pk)

        self.assertEqual(
            asignada.disponibilidad,
            self.cupo
        )

    def test_dashboard(self):

        respuesta = self.client.get(
            reverse("gestion:dashboard"),
            {"semana": self.semana.isoformat()}
        )

        self.assertEqual(respuesta.status_code, 200)

        self.assertEqual(
            respuesta.context["capacidad"], 1
        )

        self.assertEqual(
            respuesta.context["total_solicitudes"], 1
        )

    def test_modulo_matematico(self):

        respuesta = self.client.get(
            reverse("gestion:matematicas"),
            {"semana": self.semana.isoformat()}
        )

        self.assertEqual(respuesta.status_code, 200)

        self.assertEqual(
            respuesta.context["vector"],
            [1, 0, 0, 0, 0]
        )