"""Domain value objects."""

from dataclasses import dataclass


@dataclass
class Cnpj:
    value: str


@dataclass
class Endereco:
    logradouro: str
    numero: str
    bairro: str
    cidade: str
    estado: str
    cep: str
