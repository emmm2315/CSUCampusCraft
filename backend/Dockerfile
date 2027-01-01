FROM golang:1.25-alpine AS build
WORKDIR /src
COPY go.mod go.sum ./
RUN go mod download
COPY *.go ./
COPY migrations ./migrations
RUN CGO_ENABLED=0 go build -trimpath -o /campuscraft .

FROM scratch
COPY --from=build /etc/ssl/certs/ca-certificates.crt /etc/ssl/certs/ca-certificates.crt
COPY --from=build /campuscraft /campuscraft
USER 65532:65532
EXPOSE 8090
ENTRYPOINT ["/campuscraft"]

ARG REVISION=local
LABEL org.opencontainers.image.revision=$REVISION
