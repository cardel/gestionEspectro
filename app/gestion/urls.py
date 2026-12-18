from django.urls import path

from . import views

app_name = "gestion"

urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("demo/", views.entrar_demo, name="entrar_demo"),
    path("consultas/", views.consultas, name="consultas"),
    path("generador/", views.generador, name="generador"),
    path("entradas/", views.entradas, name="entradas"),
    path("entradas/<int:pk>/", views.entrada, name="entrada"),
    path("entradas/<int:pk>/xml/", views.entrada_xml, name="entrada_xml"),
    path("entradas/<int:pk>/borrar/", views.entrada_borrar, name="entrada_borrar"),
    path("restricciones/", views.restricciones, name="restricciones"),
    path("genetico/", views.aplicativo_genetico, name="genetico"),
    path("salidas/", views.salidas, name="salidas"),
    path("salidas/comparar/<str:ids>/", views.comparar, name="comparar"),
    path("salidas/<int:pk>/", views.salida, name="salida"),
    path("salidas/<int:pk>/xml/", views.salida_xml, name="salida_xml"),
    path("salidas/<int:pk>/borrar/", views.salida_borrar, name="salida_borrar"),
    path("salidas/<int:pk>/actualizar-base/", views.actualizar_base, name="actualizar_base"),
]
