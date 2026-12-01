{{- define "sb.name" -}}
{{- .Release.Name | trunc 50 | trimSuffix "-" -}}
{{- end -}}
{{- define "sb.labels" -}}
app.kubernetes.io/name: securebank
app.kubernetes.io/instance: {{ .Release.Name }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- end -}}
{{- define "sb.env" -}}
- name: PG_PASSWORD
  valueFrom:
    secretKeyRef:
      name: {{ .Values.database.existingSecret }}
      key: POSTGRES_PASSWORD
- name: DATABASE_URL
  value: {{ printf "postgresql://%s:$(PG_PASSWORD)@%s-postgres:5432/%s" .Values.database.user (include "sb.name" .) .Values.database.name | quote }}
- name: ENVIRONMENT
  value: {{ .Values.config.environment | quote }}
- name: APP_VERSION
  value: {{ .Values.api.image.tag | quote }}
- name: COOKIE_SECURE
  value: {{ .Values.config.cookieSecure | quote }}
- name: SESSION_HOURS
  value: {{ .Values.config.sessionHours | quote }}
- name: ALLOWED_ORIGINS
  value: {{ join "," .Values.config.allowedOrigins | quote }}
{{- end -}}
