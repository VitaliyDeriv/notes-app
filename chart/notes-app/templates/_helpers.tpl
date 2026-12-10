{{/* Коротке ім'я чарта */}}
{{- define "notes-app.name" -}}
{{- default .Chart.Name .Values.nameOverride | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*
Повне ім'я: <release>-<chart> (або просто <release>, якщо воно вже містить назву чарта).
Обрізається до 63 символів (обмеження DNS-імен Kubernetes).
*/}}
{{- define "notes-app.fullname" -}}
{{- if .Values.fullnameOverride }}
{{- .Values.fullnameOverride | trunc 63 | trimSuffix "-" }}
{{- else }}
{{- $name := default .Chart.Name .Values.nameOverride }}
{{- if contains $name .Release.Name }}
{{- .Release.Name | trunc 63 | trimSuffix "-" }}
{{- else }}
{{- printf "%s-%s" .Release.Name $name | trunc 63 | trimSuffix "-" }}
{{- end }}
{{- end }}
{{- end }}

{{/* Ім'я компонента: <fullname>-<component>. Виклик: include "notes-app.componentName" (dict "root" . "component" "api") */}}
{{- define "notes-app.componentName" -}}
{{- printf "%s-%s" (include "notes-app.fullname" .root) .component | trunc 63 | trimSuffix "-" }}
{{- end }}

{{- define "notes-app.chart" -}}
{{- printf "%s-%s" .Chart.Name .Chart.Version | replace "+" "_" | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/* Описові мітки, що не беруть участі в селекторах */}}
{{- define "notes-app.commonLabels" -}}
helm.sh/chart: {{ include "notes-app.chart" . }}
app.kubernetes.io/part-of: {{ include "notes-app.name" . }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- end }}

{{/* Набір міток для об'єктів рівня релізу (ConfigMap, Secret, Ingress, хуки) */}}
{{- define "notes-app.labels" -}}
app.kubernetes.io/name: {{ include "notes-app.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{ include "notes-app.commonLabels" . }}
{{- end }}

{{/* Мітки-селектори компонента. Виклик: include "notes-app.selectorLabels" (dict "root" . "component" "api") */}}
{{- define "notes-app.selectorLabels" -}}
app.kubernetes.io/name: {{ include "notes-app.name" .root }}
app.kubernetes.io/instance: {{ .root.Release.Name }}
app.kubernetes.io/component: {{ .component }}
{{- end }}

{{/* Повний набір міток компонента = селектори + описові мітки */}}
{{- define "notes-app.componentLabels" -}}
{{ include "notes-app.selectorLabels" . }}
{{ include "notes-app.commonLabels" .root }}
{{- end }}

{{/* Повна адреса образу: repository:tag (tag за замовчуванням = appVersion) */}}
{{- define "notes-app.image" -}}
{{- printf "%s:%s" .image.repository (default .root.Chart.AppVersion .image.tag | toString) }}
{{- end }}

{{- define "notes-app.configMapName" -}}
{{ include "notes-app.componentName" (dict "root" . "component" "config") }}
{{- end }}

{{- define "notes-app.secretName" -}}
{{ include "notes-app.componentName" (dict "root" . "component" "secret") }}
{{- end }}
