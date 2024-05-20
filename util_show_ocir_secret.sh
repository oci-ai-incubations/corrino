#!/usr/bin/env bash
kubectl get secret ocirsecret -o yaml
kubectl get secret ocirsecret -o go-template='{{range $k,$v := .data}}{{printf "%s: " $k}}{{if not $v}}{{$v}}{{else}}{{$v | base64decode}}{{end}}{{"\n"}}{{end}}'
