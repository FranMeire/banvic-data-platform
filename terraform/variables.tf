variable "namespace" { default = "banvic-platform" }
variable "postgres_db" { default = "banvic_dw" }
variable "postgres_user" { default = "banvic_admin" }
variable "postgres_password" {
  type      = string
  sensitive = true
}
