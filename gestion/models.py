from datetime import timedelta

from django.db import models
from django.core.exceptions import ValidationError
from django.db.models import Q


class Institucion(models.Model):
    nombre = models.CharField(max_length=150, unique=True)
    activo = models.BooleanField(default=True)

    def __str__(self):
        return self.nombre


class Practicante(models.Model):
    institucion = models.ForeignKey(
        Institucion,
        on_delete=models.PROTECT,
        related_name="practicantes"
    )

    nombre = models.CharField(max_length=100)
    activo = models.BooleanField(default=True)

    def __str__(self):
        return self.nombre


class Disponibilidad(models.Model):
    practicante = models.ForeignKey(
        Practicante,
        on_delete=models.PROTECT,
        related_name="disponibilidades"
    )

    fecha = models.DateField()
    hora_inicio = models.TimeField()
    hora_fin = models.TimeField()

    class Meta:
        ordering = ["fecha", "hora_inicio"]

        constraints = [
            models.CheckConstraint(
                condition=Q(hora_fin__gt=models.F("hora_inicio")),
                name="horario_valido"
            ),
            models.UniqueConstraint(
                fields=["practicante", "fecha", "hora_inicio"],
                name="horario_unico"
            )
        ]

    def clean(self):
        super().clean()

        if self.fecha and self.fecha.weekday() > 4:
            raise ValidationError(
                "Solo se permiten horarios de lunes a viernes."
            )

        if not self.hora_inicio or not self.hora_fin:
            return

        if self.hora_fin <= self.hora_inicio:
            raise ValidationError(
                "La hora de término debe ser posterior al inicio."
            )

        if self.practicante_id and self.fecha:
            horarios = Disponibilidad.objects.filter(
                practicante_id=self.practicante_id,
                fecha=self.fecha,
                hora_inicio__lt=self.hora_fin,
                hora_fin__gt=self.hora_inicio
            ).exclude(pk=self.pk)

            if horarios.exists():
                raise ValidationError(
                    "El practicante ya tiene un horario superpuesto."
                )

    def __str__(self):
        return (
            f"{self.practicante} - "
            f"{self.fecha} - {self.hora_inicio}"
        )


class Solicitud(models.Model):

    class Estado(models.TextChoices):
        PENDIENTE = "PENDIENTE", "Pendiente"
        ASIGNADA = "ASIGNADA", "Asignada"
        CANCELADA = "CANCELADA", "Cancelada"

    codigo_estudiante = models.CharField(max_length=30)
    semana = models.DateField()
    fecha_registro = models.DateTimeField(auto_now_add=True)

    estado = models.CharField(
        max_length=15,
        choices=Estado.choices,
        default=Estado.PENDIENTE
    )

    disponibilidad = models.ForeignKey(
        Disponibilidad,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="solicitudes"
    )

    class Meta:
        ordering = ["-fecha_registro"]

        constraints = [
            models.UniqueConstraint(
                fields=["disponibilidad"],
                condition=Q(estado="ASIGNADA"),
                name="cupo_asignado_unico"
            ),
            models.CheckConstraint(
                condition=(
                    Q(
                        estado="ASIGNADA",
                        disponibilidad__isnull=False
                    )
                    |
                    Q(
                        estado__in=["PENDIENTE", "CANCELADA"],
                        disponibilidad__isnull=True
                    )
                ),
                name="estado_disponibilidad_valido"
            )
        ]

    def clean(self):
        super().clean()

        if self.semana and self.semana.weekday() != 0:
            raise ValidationError({
                "semana": "Debes seleccionar el lunes de la semana."
            })

        if self.disponibilidad_id and self.semana:
            fecha = self.disponibilidad.fecha
            ultimo_dia = self.semana + timedelta(days=4)

            if not self.semana <= fecha <= ultimo_dia:
                raise ValidationError(
                    "El cupo debe pertenecer a la semana solicitada."
                )

    def __str__(self):
        return f"{self.codigo_estudiante} - {self.estado}"