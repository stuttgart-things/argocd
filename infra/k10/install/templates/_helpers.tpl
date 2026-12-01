{{- define "k10.appName" -}}
{{- .Values.applicationName | default (printf "k10-%s" (sha1sum .Values.destination.server | trunc 8)) -}}
{{- end -}}
