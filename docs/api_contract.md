# API Contract

## Autenticacao

- `POST /auth/login`
- `POST /auth/refresh`
- `POST /auth/logout`

## Leads

- `GET /leads`
- `GET /leads/{lead_id}`
- `PATCH /leads/{lead_id}/status`

Filtros de `GET /leads`:

- `status`
- `cidade`
- `estado`
- `segmento`
- `prioridade_minima`
- `com_contato`
- `com_cnpj`
- `limite`
- `offset`

## Prospeccao

- `POST /prospeccao/cnpj`

Payload:

```json
{
  "uf": "MG",
  "municipio": "Betim",
  "termo": "alimentos",
  "cnaes": ["10", "11", "493"],
  "limite": 50,
  "salvar_como_lead": true,
  "score_minimo": 40
}
```

## Analytics

- `GET /analytics/overview`
- `GET /analytics/funnel`
- `GET /analytics/by-city`
- `GET /analytics/by-segment`

## Exports

- `POST /exports/leads`

Exige token valido e permissao `export:csv`.
