sum by (env) (rate(app_errors_total{student="Yoklyrky"}[5m]))

[
  {
    "metric": {
      "env": "integration"
    },
    "value": [
      1797693439.877,
      "0"
    ],
    "group": 1
  }
]

histogram_quantile(
  0.95,
  sum by (le, env) (rate(app_request_seconds_bucket{student="Yoklyrky"}[5m]))
)

[
  {
    "metric": {
      "env": "integration"
    },
    "value": [
      1797693439.877,
      "0.006749999999999999"
    ],
    "group": 1
  }
]

sum by (env, route) (rate(app_requests_total{student="Yoklyrky"}[5m]))

[
  {
    "metric": {
      "env": "integration",
      "route": "/ready"
    },
    "value": [
      1797693439.877,
      "0"
    ],
    "group": 1
  },
  {
    "metric": {
      "env": "integration",
      "route": "/version"
    },
    "value": [
      1797693439.877,
      "0.05"
    ],
    "group": 1
  },
  {
    "metric": {
      "env": "integration",
      "route": "/whoami"
    },
    "value": [
      1797693439.877,
      "0.03333333333333333"
    ],
    "group": 1
  }
]