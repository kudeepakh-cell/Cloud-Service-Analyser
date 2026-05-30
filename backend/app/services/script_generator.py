from __future__ import annotations
from app.models.schemas import ScriptRequest, GeneratedScript, ScriptGenerationResult

# ──────────────────────────────────────────────────────────────────────────────
# Helper: provider-specific Terraform snippets
# ──────────────────────────────────────────────────────────────────────────────

def _tf_provider_block(provider: str, project: str) -> str:
    blocks = {
        "aws": f"""\
terraform {{
  required_version = ">= 1.6"
  required_providers {{
    aws = {{ source = "hashicorp/aws", version = "~> 5.0" }}
  }}
  # Uncomment to store state remotely:
  # backend "s3" {{
  #   bucket = "{project}-tf-state"
  #   key    = "prod/terraform.tfstate"
  #   region = var.region
  # }}
}}

provider "aws" {{
  region = var.region
  default_tags {{ tags = {{ Project = var.project_name, ManagedBy = "terraform" }} }}
}}

data "aws_availability_zones" "available" {{}}
""",
        "azure": f"""\
terraform {{
  required_version = ">= 1.6"
  required_providers {{
    azurerm = {{ source = "hashicorp/azurerm", version = "~> 3.0" }}
  }}
}}

provider "azurerm" {{
  features {{}}
}}

resource "azurerm_resource_group" "main" {{
  name     = "${{var.project_name}}-rg"
  location = var.region
  tags     = {{ Project = var.project_name, ManagedBy = "terraform" }}
}}
""",
        "gcp": f"""\
terraform {{
  required_version = ">= 1.6"
  required_providers {{
    google = {{ source = "hashicorp/google", version = "~> 5.0" }}
  }}
}}

provider "google" {{
  project = var.project_id
  region  = var.region
}}
""",
        "digitalocean": f"""\
terraform {{
  required_version = ">= 1.6"
  required_providers {{
    digitalocean = {{ source = "digitalocean/digitalocean", version = "~> 2.0" }}
  }}
}}

provider "digitalocean" {{
  token = var.do_token
}}
""",
        "oracle": f"""\
terraform {{
  required_version = ">= 1.6"
  required_providers {{
    oci = {{ source = "oracle/oci", version = "~> 5.0" }}
  }}
}}

provider "oci" {{
  region           = var.region
  tenancy_ocid     = var.tenancy_ocid
  user_ocid        = var.user_ocid
  fingerprint      = var.fingerprint
  private_key_path = var.private_key_path
}}
""",
        "ibm": f"""\
terraform {{
  required_version = ">= 1.6"
  required_providers {{
    ibm = {{ source = "IBM-Cloud/ibm", version = "~> 1.63" }}
  }}
}}

provider "ibm" {{
  region           = var.region
  ibmcloud_api_key = var.ibmcloud_api_key
}}
""",
        "linode": f"""\
terraform {{
  required_version = ">= 1.6"
  required_providers {{
    linode = {{ source = "linode/linode", version = "~> 2.0" }}
  }}
}}

provider "linode" {{
  token = var.linode_token
}}
""",
    }
    return blocks.get(provider, f'# Provider "{provider}" — configure manually\n')


def _tf_networking(provider: str, project: str) -> str:
    blocks = {
        "aws": f"""\
# ── Networking ────────────────────────────────────────────────────────────────
resource "aws_vpc" "main" {{
  cidr_block           = "10.0.0.0/16"
  enable_dns_hostnames = true
  enable_dns_support   = true
  tags = {{ Name = "${{var.project_name}}-vpc" }}
}}

resource "aws_subnet" "private" {{
  count             = 2
  vpc_id            = aws_vpc.main.id
  cidr_block        = "10.0.${{count.index + 1}}.0/24"
  availability_zone = data.aws_availability_zones.available.names[count.index]
  tags = {{ Name = "${{var.project_name}}-private-${{count.index + 1}}" }}
}}

resource "aws_subnet" "public" {{
  count                   = 2
  vpc_id                  = aws_vpc.main.id
  cidr_block              = "10.0.${{count.index + 10}}.0/24"
  availability_zone       = data.aws_availability_zones.available.names[count.index]
  map_public_ip_on_launch = true
  tags = {{ Name = "${{var.project_name}}-public-${{count.index + 1}}" }}
}}

resource "aws_internet_gateway" "main" {{
  vpc_id = aws_vpc.main.id
  tags   = {{ Name = "${{var.project_name}}-igw" }}
}}
""",
        "azure": """\
# ── Networking ────────────────────────────────────────────────────────────────
resource "azurerm_virtual_network" "main" {
  name                = "${var.project_name}-vnet"
  address_space       = ["10.0.0.0/16"]
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
}

resource "azurerm_subnet" "app" {
  name                 = "app-subnet"
  resource_group_name  = azurerm_resource_group.main.name
  virtual_network_name = azurerm_virtual_network.main.name
  address_prefixes     = ["10.0.1.0/24"]
}

resource "azurerm_subnet" "db" {
  name                 = "db-subnet"
  resource_group_name  = azurerm_resource_group.main.name
  virtual_network_name = azurerm_virtual_network.main.name
  address_prefixes     = ["10.0.2.0/24"]
  service_endpoints    = ["Microsoft.Sql"]
}
""",
        "gcp": """\
# ── Networking ────────────────────────────────────────────────────────────────
resource "google_compute_network" "main" {
  name                    = "${var.project_name}-vpc"
  auto_create_subnetworks = false
}

resource "google_compute_subnetwork" "app" {
  name          = "${var.project_name}-app-subnet"
  ip_cidr_range = "10.0.1.0/24"
  region        = var.region
  network       = google_compute_network.main.id

  secondary_ip_range {
    range_name    = "pods"
    ip_cidr_range = "10.100.0.0/16"
  }
  secondary_ip_range {
    range_name    = "services"
    ip_cidr_range = "10.101.0.0/16"
  }
}
""",
        "digitalocean": """\
# ── Networking ────────────────────────────────────────────────────────────────
resource "digitalocean_vpc" "main" {
  name   = "${var.project_name}-vpc"
  region = var.region
}
""",
        "oracle": """\
# ── Networking ────────────────────────────────────────────────────────────────
resource "oci_core_vcn" "main" {
  compartment_id = var.compartment_ocid
  cidr_blocks    = ["10.0.0.0/16"]
  display_name   = "${var.project_name}-vcn"
}
""",
        "ibm": """\
# ── Networking ────────────────────────────────────────────────────────────────
resource "ibm_is_vpc" "main" {
  name = "${var.project_name}-vpc"
}

resource "ibm_is_subnet" "app" {
  name                     = "${var.project_name}-app-subnet"
  vpc                      = ibm_is_vpc.main.id
  zone                     = "${var.region}-1"
  total_ipv4_address_count = 256
}
""",
        "linode": """\
# ── Networking ────────────────────────────────────────────────────────────────
# Linode uses shared VPC / VLAN for private networking
# resource "linode_vpc" "main" {
#   label  = "${var.project_name}-vpc"
#   region = var.region
# }
""",
    }
    return blocks.get(provider, "")


def _tf_compute(provider: str, project: str, container_strategy: str) -> str:
    if container_strategy == "kubernetes":
        blocks = {
            "aws": """\
# ── EKS Cluster ───────────────────────────────────────────────────────────────
resource "aws_iam_role" "eks" {
  name = "${var.project_name}-eks-role"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{ Action = "sts:AssumeRole", Effect = "Allow",
      Principal = { Service = "eks.amazonaws.com" } }]
  })
}

resource "aws_iam_role_policy_attachment" "eks_cluster" {
  role       = aws_iam_role.eks.name
  policy_arn = "arn:aws:iam::aws:policy/AmazonEKSClusterPolicy"
}

resource "aws_eks_cluster" "main" {
  name     = "${var.project_name}-cluster"
  role_arn = aws_iam_role.eks.arn
  version  = "1.29"

  vpc_config {
    subnet_ids              = concat(aws_subnet.private[*].id, aws_subnet.public[*].id)
    endpoint_private_access = true
    endpoint_public_access  = true
  }
  depends_on = [aws_iam_role_policy_attachment.eks_cluster]
}

resource "aws_iam_role" "eks_nodes" {
  name = "${var.project_name}-eks-nodes-role"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{ Action = "sts:AssumeRole", Effect = "Allow",
      Principal = { Service = "ec2.amazonaws.com" } }]
  })
}

resource "aws_iam_role_policy_attachment" "eks_worker_node" {
  role       = aws_iam_role.eks_nodes.name
  policy_arn = "arn:aws:iam::aws:policy/AmazonEKSWorkerNodePolicy"
}

resource "aws_eks_node_group" "main" {
  cluster_name    = aws_eks_cluster.main.name
  node_group_name = "${var.project_name}-nodes"
  node_role_arn   = aws_iam_role.eks_nodes.arn
  subnet_ids      = aws_subnet.private[*].id

  scaling_config {
    desired_size = var.node_desired
    min_size     = var.node_min
    max_size     = var.node_max
  }
  instance_types = [var.node_instance_type]
  depends_on     = [aws_iam_role_policy_attachment.eks_worker_node]
}
""",
            "azure": """\
# ── AKS Cluster ───────────────────────────────────────────────────────────────
resource "azurerm_kubernetes_cluster" "main" {
  name                = "${var.project_name}-aks"
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
  dns_prefix          = var.project_name
  kubernetes_version  = "1.29"

  default_node_pool {
    name            = "system"
    node_count      = var.node_desired
    vm_size         = var.node_vm_size
    vnet_subnet_id  = azurerm_subnet.app.id
    enable_auto_scaling = true
    min_count       = var.node_min
    max_count       = var.node_max
  }

  identity { type = "SystemAssigned" }

  network_profile {
    network_plugin    = "azure"
    load_balancer_sku = "standard"
  }
}
""",
            "gcp": """\
# ── GKE Cluster ───────────────────────────────────────────────────────────────
resource "google_container_cluster" "main" {
  name     = "${var.project_name}-gke"
  location = var.region
  network  = google_compute_network.main.id
  subnetwork = google_compute_subnetwork.app.id

  remove_default_node_pool = true
  initial_node_count       = 1

  ip_allocation_policy {
    cluster_secondary_range_name  = "pods"
    services_secondary_range_name = "services"
  }
}

resource "google_container_node_pool" "main" {
  name       = "${var.project_name}-nodes"
  cluster    = google_container_cluster.main.id
  location   = var.region

  autoscaling {
    min_node_count = var.node_min
    max_node_count = var.node_max
  }

  node_config {
    machine_type = var.node_machine_type
    oauth_scopes = ["https://www.googleapis.com/auth/cloud-platform"]
  }
}
""",
            "digitalocean": """\
# ── DOKS Cluster ──────────────────────────────────────────────────────────────
resource "digitalocean_kubernetes_cluster" "main" {
  name    = "${var.project_name}-k8s"
  region  = var.region
  version = "1.29"
  vpc_uuid = digitalocean_vpc.main.id

  node_pool {
    name       = "worker-pool"
    size       = var.node_size
    auto_scale = true
    min_nodes  = var.node_min
    max_nodes  = var.node_max
  }
}
""",
            "oracle": """\
# ── OKE Cluster ───────────────────────────────────────────────────────────────
resource "oci_containerengine_cluster" "main" {
  compartment_id     = var.compartment_ocid
  kubernetes_version = "v1.29.1"
  name               = "${var.project_name}-oke"
  vcn_id             = oci_core_vcn.main.id
  endpoint_config { is_public_ip_enabled = false }
}
""",
            "ibm": """\
# ── IKS Cluster ───────────────────────────────────────────────────────────────
resource "ibm_container_cluster" "main" {
  name              = "${var.project_name}-iks"
  datacenter        = "${var.region}-1"
  default_pool_size = var.node_desired
  machine_type      = var.node_machine_type
  hardware          = "shared"
  resource_group_id = ibm_resource_group.main.id
}
""",
            "linode": """\
# ── LKE Cluster ───────────────────────────────────────────────────────────────
resource "linode_lke_cluster" "main" {
  label       = "${var.project_name}-lke"
  k8s_version = "1.29"
  region      = var.region

  pool {
    type  = var.node_type
    count = var.node_desired
  }
}
""",
        }
        return blocks.get(provider, "")
    return ""


def _tf_services(provider: str, project: str, services: list) -> str:
    snippets = []
    p = provider

    if "database" in services:
        db = {
            "aws": """\
# ── RDS Database ──────────────────────────────────────────────────────────────
resource "aws_db_subnet_group" "main" {
  name       = "${var.project_name}-db-subnets"
  subnet_ids = aws_subnet.private[*].id
}

resource "aws_db_instance" "main" {
  identifier           = "${var.project_name}-db"
  engine               = "postgres"
  engine_version       = "16.1"
  instance_class       = var.db_instance_class
  allocated_storage    = var.db_storage_gb
  db_name              = var.db_name
  username             = var.db_username
  password             = var.db_password
  db_subnet_group_name = aws_db_subnet_group.main.name
  multi_az             = var.multi_az
  skip_final_snapshot  = false
  deletion_protection  = true
}
""",
            "azure": """\
# ── Azure Database for PostgreSQL ─────────────────────────────────────────────
resource "azurerm_postgresql_flexible_server" "main" {
  name                   = "${var.project_name}-db"
  resource_group_name    = azurerm_resource_group.main.name
  location               = azurerm_resource_group.main.location
  version                = "16"
  administrator_login    = var.db_username
  administrator_password = var.db_password
  storage_mb             = var.db_storage_gb * 1024
  sku_name               = var.db_sku
  zone                   = "1"
}
""",
            "gcp": """\
# ── Cloud SQL ─────────────────────────────────────────────────────────────────
resource "google_sql_database_instance" "main" {
  name             = "${var.project_name}-db"
  database_version = "POSTGRES_16"
  region           = var.region

  settings {
    tier              = var.db_tier
    disk_autoresize   = true
    availability_type = var.multi_region ? "REGIONAL" : "ZONAL"
    backup_configuration { enabled = true }
  }
  deletion_protection = true
}

resource "google_sql_database" "main" {
  name     = var.db_name
  instance = google_sql_database_instance.main.name
}
""",
            "digitalocean": """\
# ── Managed PostgreSQL ────────────────────────────────────────────────────────
resource "digitalocean_database_cluster" "main" {
  name       = "${var.project_name}-db"
  engine     = "pg"
  version    = "16"
  size       = var.db_node_size
  region     = var.region
  node_count = var.db_node_count
  private_network_uuid = digitalocean_vpc.main.id
}
""",
            "oracle": """\
# ── Autonomous Database ───────────────────────────────────────────────────────
resource "oci_database_autonomous_database" "main" {
  compartment_id           = var.compartment_ocid
  db_name                  = var.db_name
  display_name             = "${var.project_name}-adb"
  db_workload              = "OLTP"
  is_free_tier             = false
  cpu_core_count           = var.db_cpu_count
  data_storage_size_in_tbs = 1
  admin_password           = var.db_password
}
""",
            "ibm": """\
# ── IBM Databases for PostgreSQL ─────────────────────────────────────────────
resource "ibm_database" "main" {
  name              = "${var.project_name}-db"
  service           = "databases-for-postgresql"
  plan              = "standard"
  location          = var.region
  adminpassword     = var.db_password
  resource_group_id = ibm_resource_group.main.id

  group {
    group_id = "member"
    memory   { allocation_mb = 3072 }
    disk     { allocation_mb = var.db_storage_gb * 1024 }
  }
}
""",
            "linode": """\
# ── Linode Managed PostgreSQL ─────────────────────────────────────────────────
resource "linode_database_postgresql" "main" {
  label           = "${var.project_name}-db"
  engine_id       = "postgresql/16"
  region          = var.region
  type            = var.db_node_type
  cluster_size    = 1
  allow_list      = ["0.0.0.0/0"]  # Restrict in production
}
""",
        }
        snippets.append(db.get(p, ""))

    if "cache" in services:
        cache = {
            "aws": """\
# ── ElastiCache Redis ─────────────────────────────────────────────────────────
resource "aws_elasticache_subnet_group" "main" {
  name       = "${var.project_name}-cache-subnets"
  subnet_ids = aws_subnet.private[*].id
}

resource "aws_elasticache_cluster" "main" {
  cluster_id           = "${var.project_name}-cache"
  engine               = "redis"
  node_type            = var.cache_node_type
  num_cache_nodes      = 1
  parameter_group_name = "default.redis7"
  port                 = 6379
  subnet_group_name    = aws_elasticache_subnet_group.main.name
}
""",
            "azure": """\
# ── Azure Cache for Redis ─────────────────────────────────────────────────────
resource "azurerm_redis_cache" "main" {
  name                = "${var.project_name}-redis"
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
  capacity            = 1
  family              = "C"
  sku_name            = "Standard"
  enable_non_ssl_port = false
  minimum_tls_version = "1.2"
}
""",
            "gcp": """\
# ── Memorystore Redis ─────────────────────────────────────────────────────────
resource "google_redis_instance" "main" {
  name           = "${var.project_name}-redis"
  memory_size_gb = var.cache_memory_gb
  region         = var.region
  redis_version  = "REDIS_7_0"
  tier           = "STANDARD_HA"
}
""",
            "digitalocean": """\
# ── Managed Redis ─────────────────────────────────────────────────────────────
resource "digitalocean_database_cluster" "redis" {
  name     = "${var.project_name}-redis"
  engine   = "redis"
  version  = "7"
  size     = "db-s-1vcpu-1gb"
  region   = var.region
  node_count = 1
  private_network_uuid = digitalocean_vpc.main.id
}
""",
        }
        snippets.append(cache.get(p, f"# Cache: configure {p} Redis equivalent manually\n"))

    if "storage" in services:
        storage = {
            "aws": """\
# ── S3 Bucket ─────────────────────────────────────────────────────────────────
resource "aws_s3_bucket" "main" {
  bucket        = "${var.project_name}-storage-${random_id.suffix.hex}"
  force_destroy = false
}

resource "aws_s3_bucket_versioning" "main" {
  bucket = aws_s3_bucket.main.id
  versioning_configuration { status = "Enabled" }
}

resource "random_id" "suffix" { byte_length = 4 }
""",
            "azure": """\
# ── Blob Storage ──────────────────────────────────────────────────────────────
resource "azurerm_storage_account" "main" {
  name                     = "${replace(var.project_name, "-", "")}store"
  resource_group_name      = azurerm_resource_group.main.name
  location                 = azurerm_resource_group.main.location
  account_tier             = "Standard"
  account_replication_type = "GRS"
  min_tls_version          = "TLS1_2"
}
""",
            "gcp": """\
# ── Cloud Storage ─────────────────────────────────────────────────────────────
resource "google_storage_bucket" "main" {
  name          = "${var.project_name}-storage"
  location      = upper(var.region)
  force_destroy = false

  versioning { enabled = true }
  uniform_bucket_level_access = true
}
""",
        }
        snippets.append(storage.get(p, f"# Storage: configure {p} object storage manually\n"))

    if "queue" in services:
        queue = {
            "aws": """\
# ── SQS Queue ─────────────────────────────────────────────────────────────────
resource "aws_sqs_queue" "main" {
  name                      = "${var.project_name}-queue.fifo"
  fifo_queue                = true
  content_based_deduplication = true
  message_retention_seconds = 86400
  visibility_timeout_seconds = 30
}
""",
            "azure": """\
# ── Service Bus ───────────────────────────────────────────────────────────────
resource "azurerm_servicebus_namespace" "main" {
  name                = "${var.project_name}-sb"
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
  sku                 = "Standard"
}

resource "azurerm_servicebus_queue" "main" {
  name         = "${var.project_name}-queue"
  namespace_id = azurerm_servicebus_namespace.main.id
}
""",
            "gcp": """\
# ── Cloud Pub/Sub ─────────────────────────────────────────────────────────────
resource "google_pubsub_topic" "main" {
  name = "${var.project_name}-topic"
}

resource "google_pubsub_subscription" "main" {
  name  = "${var.project_name}-subscription"
  topic = google_pubsub_topic.main.name
  ack_deadline_seconds = 20
}
""",
        }
        snippets.append(queue.get(p, f"# Queue: configure {p} message queue manually\n"))

    if "monitoring" in services or True:  # always include monitoring
        mon = {
            "aws": """\
# ── CloudWatch Alarms (basic) ─────────────────────────────────────────────────
resource "aws_cloudwatch_metric_alarm" "cpu_high" {
  alarm_name          = "${var.project_name}-cpu-high"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 2
  metric_name         = "CPUUtilization"
  namespace           = "AWS/EKS"
  period              = 120
  statistic           = "Average"
  threshold           = 80
  alarm_description   = "CPU usage above 80%"
}
""",
            "azure": """\
# ── Application Insights ──────────────────────────────────────────────────────
resource "azurerm_application_insights" "main" {
  name                = "${var.project_name}-appinsights"
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
  application_type    = "web"
}
""",
            "gcp": """\
# ── Cloud Monitoring Alert ────────────────────────────────────────────────────
resource "google_monitoring_alert_policy" "cpu_high" {
  display_name = "${var.project_name} CPU High"
  combiner     = "OR"
  conditions {
    display_name = "CPU > 80%"
    condition_threshold {
      filter          = "resource.type=\"k8s_container\""
      comparison      = "COMPARISON_GT"
      threshold_value = 0.8
      duration        = "120s"
    }
  }
}
""",
        }
        snippets.append(mon.get(p, ""))

    return "\n".join(s for s in snippets if s)


def _tf_variables(provider: str, project: str) -> str:
    common = f"""\
variable "project_name" {{
  description = "Project name prefix for all resources"
  type        = string
  default     = "{project}"
}}

variable "environment" {{
  description = "Deployment environment (prod/staging/dev)"
  type        = string
  default     = "prod"
}}

variable "region" {{
  description = "Primary cloud region"
  type        = string
  default     = {'"us-east-1"' if provider == 'aws' else '"eastus"' if provider == 'azure' else '"us-central1"' if provider == 'gcp' else '"nyc3"' if provider == 'digitalocean' else '"us-ashburn-1"' if provider == 'oracle' else '"us-south"' if provider == 'ibm' else '"us-east"'}
}}

variable "node_desired" {{
  description = "Desired number of K8s nodes"
  type        = number
  default     = 2
}}

variable "node_min" {{
  description = "Minimum number of K8s nodes"
  type        = number
  default     = 1
}}

variable "node_max" {{
  description = "Maximum number of K8s nodes"
  type        = number
  default     = 5
}}

variable "node_instance_type" {{
  description = "Instance type for K8s nodes"
  type        = string
  default     = {'"t3.medium"' if provider == 'aws' else '"Standard_D2s_v3"' if provider == 'azure' else '"e2-standard-2"' if provider == 'gcp' else '"s-2vcpu-4gb"' if provider == 'digitalocean' else '"g6-standard-2"'}
}}

variable "db_name"     {{ type = string; default = "{project.replace('-', '_')}_db" }}
variable "db_username" {{ type = string; default = "dbadmin" }}
variable "db_password" {{ type = string; sensitive = true }}
variable "db_storage_gb" {{ type = number; default = 20 }}
variable "multi_az"    {{ type = bool;   default = false }}
"""
    extras = {
        "aws": """\
variable "db_instance_class" { type = string; default = "db.t3.micro" }
variable "cache_node_type"   { type = string; default = "cache.t3.micro" }
""",
        "azure": """\
variable "db_sku"    { type = string; default = "B_Standard_B1ms" }
variable "node_vm_size" { type = string; default = "Standard_D2s_v3" }
""",
        "gcp": """\
variable "db_tier"         { type = string; default = "db-f1-micro" }
variable "node_machine_type" { type = string; default = "e2-medium" }
variable "cache_memory_gb"  { type = number; default = 1 }
variable "project_id"       { type = string }
variable "multi_region"     { type = bool;   default = false }
""",
        "digitalocean": """\
variable "do_token"      { type = string; sensitive = true }
variable "db_node_size"  { type = string; default = "db-s-1vcpu-1gb" }
variable "db_node_count" { type = number; default = 1 }
variable "node_size"     { type = string; default = "s-2vcpu-4gb" }
""",
        "oracle": """\
variable "tenancy_ocid"     { type = string }
variable "user_ocid"        { type = string }
variable "fingerprint"      { type = string }
variable "private_key_path" { type = string }
variable "compartment_ocid" { type = string }
variable "db_cpu_count"     { type = number; default = 1 }
""",
        "ibm": """\
variable "ibmcloud_api_key"  { type = string; sensitive = true }
variable "node_machine_type" { type = string; default = "bx2.2x8" }
""",
        "linode": """\
variable "linode_token"   { type = string; sensitive = true }
variable "node_type"      { type = string; default = "g6-standard-2" }
variable "db_node_type"   { type = string; default = "g6-nanode-1" }
""",
    }
    return common + extras.get(provider, "")


def _tf_outputs(provider: str) -> str:
    outputs = {
        "aws": """\
output "eks_cluster_endpoint" {
  value     = aws_eks_cluster.main.endpoint
  sensitive = true
}
output "rds_endpoint" {
  value = try(aws_db_instance.main.endpoint, "not deployed")
}
output "s3_bucket_name" {
  value = try(aws_s3_bucket.main.bucket, "not deployed")
}
""",
        "azure": """\
output "aks_kube_config" {
  value     = try(azurerm_kubernetes_cluster.main.kube_config_raw, "not deployed")
  sensitive = true
}
output "db_fqdn" {
  value = try(azurerm_postgresql_flexible_server.main.fqdn, "not deployed")
}
output "redis_host" {
  value = try(azurerm_redis_cache.main.hostname, "not deployed")
}
""",
        "gcp": """\
output "gke_endpoint" {
  value     = try(google_container_cluster.main.endpoint, "not deployed")
  sensitive = true
}
output "db_connection" {
  value = try(google_sql_database_instance.main.connection_name, "not deployed")
}
output "storage_bucket" {
  value = try(google_storage_bucket.main.name, "not deployed")
}
""",
    }
    default = """\
output "cluster_info" {
  value = "Run: terraform output to view resource details"
}
"""
    return outputs.get(provider, default)


# ──────────────────────────────────────────────────────────────────────────────
# CI/CD templates
# ──────────────────────────────────────────────────────────────────────────────

def _cicd_github_actions(provider: str, project: str) -> str:
    registry = {
        "aws":   "# Login via aws-actions/amazon-ecr-login\n      - uses: aws-actions/configure-aws-credentials@v4\n        with:\n          role-to-assume: ${{ secrets.AWS_ROLE_ARN }}\n          aws-region: us-east-1\n      - name: Login to ECR\n        uses: aws-actions/amazon-ecr-login@v2",
        "azure": "      - uses: azure/login@v1\n        with:\n          creds: ${{ secrets.AZURE_CREDENTIALS }}\n      - name: Login to ACR\n        uses: azure/docker-login@v1\n        with:\n          login-server: ${{ secrets.ACR_LOGIN_SERVER }}\n          username: ${{ secrets.ACR_USERNAME }}\n          password: ${{ secrets.ACR_PASSWORD }}",
        "gcp":   "      - uses: google-github-actions/auth@v2\n        with:\n          workload_identity_provider: ${{ secrets.GCP_WIF_PROVIDER }}\n          service_account: ${{ secrets.GCP_SA_EMAIL }}\n      - uses: google-github-actions/setup-gcloud@v2\n      - name: Auth Docker\n        run: gcloud auth configure-docker",
    }
    registry_str = registry.get(provider, f"      # Configure {provider} container registry credentials")
    image_var = {
        "aws":   "${{ secrets.AWS_ACCOUNT_ID }}.dkr.ecr.us-east-1.amazonaws.com/" + project,
        "azure": "${{ secrets.ACR_LOGIN_SERVER }}/" + project,
        "gcp":   "gcr.io/${{ secrets.GCP_PROJECT_ID }}/" + project,
        "digitalocean": "registry.digitalocean.com/${{ secrets.DO_REGISTRY }}/" + project,
        "oracle": "${{ secrets.OCI_REGISTRY }}/" + project,
        "ibm":   "us.icr.io/${{ secrets.IBM_NAMESPACE }}/" + project,
        "linode": "${{ secrets.REGISTRY_HOSTNAME }}/" + project,
    }
    image = image_var.get(provider, f"your-registry/{project}")
    return f"""\
name: CI/CD Pipeline

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

env:
  IMAGE_NAME: {image}

jobs:
  # ── Test ──────────────────────────────────────────────────────────────────
  test:
    name: Test
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up environment
        uses: actions/setup-node@v4    # adjust for your language
        with:
          node-version: '20'
          cache: 'npm'

      - name: Install dependencies
        run: npm ci

      - name: Run tests
        run: npm test -- --coverage

      - name: Upload coverage
        uses: codecov/codecov-action@v4
        if: success()

  # ── Build & Push ──────────────────────────────────────────────────────────
  build:
    name: Build & Push Image
    runs-on: ubuntu-latest
    needs: test
    if: github.ref == 'refs/heads/main'
    outputs:
      image-tag: ${{{{ steps.meta.outputs.version }}}}

    steps:
      - uses: actions/checkout@v4

      - name: Docker meta
        id: meta
        uses: docker/metadata-action@v5
        with:
          images: ${{{{ env.IMAGE_NAME }}}}
          tags: |
            type=sha,prefix={{{{branch}}}}-
            type=raw,value=latest,enable={{{{is_default_branch}}}}

      - name: Set up QEMU
        uses: docker/setup-qemu-action@v3

      - name: Set up Buildx
        uses: docker/setup-buildx-action@v3

{registry_str}

      - name: Build and push
        uses: docker/build-push-action@v5
        with:
          context: .
          push: true
          tags: ${{{{ steps.meta.outputs.tags }}}}
          cache-from: type=gha
          cache-to: type=gha,mode=max

  # ── Deploy ────────────────────────────────────────────────────────────────
  deploy:
    name: Deploy to {provider.upper()}
    runs-on: ubuntu-latest
    needs: build
    if: github.ref == 'refs/heads/main'
    environment: production
    concurrency:
      group: production
      cancel-in-progress: false

    steps:
      - uses: actions/checkout@v4

{registry_str}

      - name: Update Kubernetes deployment
        run: |
          kubectl set image deployment/{project} \\
            app=${{{{ env.IMAGE_NAME }}}}:${{{{ needs.build.outputs.image-tag }}}} \\
            --namespace=production
          kubectl rollout status deployment/{project} --namespace=production --timeout=5m

      - name: Smoke test
        run: |
          sleep 15
          curl -f ${{{{ secrets.APP_URL }}}}/health || exit 1

      - name: Notify on failure
        if: failure()
        uses: slackapi/slack-github-action@v1
        with:
          payload: '{{"text":"Deployment of {project} FAILED on ${{{{ github.sha }}}}}}'
        env:
          SLACK_WEBHOOK_URL: ${{{{ secrets.SLACK_WEBHOOK_URL }}}}
"""


def _cicd_gitlab(provider: str, project: str) -> str:
    return f"""\
# GitLab CI/CD Pipeline for {project} on {provider.upper()}

stages:
  - test
  - build
  - deploy

variables:
  DOCKER_DRIVER: overlay2
  IMAGE_NAME: $CI_REGISTRY_IMAGE

# ── Templates ─────────────────────────────────────────────────────────────────
.docker-login: &docker-login
  before_script:
    - docker login -u $CI_REGISTRY_USER -p $CI_REGISTRY_PASSWORD $CI_REGISTRY

# ── Test ──────────────────────────────────────────────────────────────────────
test:
  stage: test
  image: node:20-alpine
  cache:
    paths: [node_modules/]
  script:
    - npm ci
    - npm test -- --coverage
  artifacts:
    reports:
      coverage_report:
        coverage_format: cobertura
        path: coverage/cobertura-coverage.xml

# ── Build ─────────────────────────────────────────────────────────────────────
build:
  stage: build
  image: docker:24
  services: [docker:24-dind]
  <<: *docker-login
  script:
    - docker build -t $IMAGE_NAME:$CI_COMMIT_SHA -t $IMAGE_NAME:latest .
    - docker push $IMAGE_NAME:$CI_COMMIT_SHA
    - docker push $IMAGE_NAME:latest
  only: [main]

# ── Deploy ────────────────────────────────────────────────────────────────────
deploy:
  stage: deploy
  image: bitnami/kubectl:latest
  environment:
    name: production
    url: $APP_URL
  script:
    - kubectl config use-context $KUBE_CONTEXT
    - kubectl set image deployment/{project} app=$IMAGE_NAME:$CI_COMMIT_SHA -n production
    - kubectl rollout status deployment/{project} -n production --timeout=5m
  only: [main]
  when: manual
  allow_failure: false
"""


def _cicd_jenkins(provider: str, project: str) -> str:
    return f"""\
// Jenkinsfile — Declarative Pipeline for {project} on {provider.upper()}

pipeline {{
    agent {{
        kubernetes {{
            yaml '''
apiVersion: v1
kind: Pod
spec:
  containers:
  - name: docker
    image: docker:24-dind
    securityContext:
      privileged: true
  - name: kubectl
    image: bitnami/kubectl:latest
    command: [cat]
    tty: true
'''
        }}
    }}

    environment {{
        IMAGE_NAME = "{project}"
        REGISTRY   = credentials('registry-credentials')
    }}

    stages {{
        stage('Checkout') {{
            steps {{ checkout scm }}
        }}

        stage('Test') {{
            steps {{
                container('docker') {{
                    sh 'docker build --target test -t $IMAGE_NAME:test .'
                    sh 'docker run --rm $IMAGE_NAME:test npm test'
                }}
            }}
            post {{
                always {{
                    junit 'test-results/**/*.xml'
                }}
            }}
        }}

        stage('Build & Push') {{
            when {{ branch 'main' }}
            steps {{
                container('docker') {{
                    sh '''
                        docker build -t $IMAGE_NAME:$BUILD_NUMBER -t $IMAGE_NAME:latest .
                        echo $REGISTRY_PSW | docker login -u $REGISTRY_USR --password-stdin
                        docker push $IMAGE_NAME:$BUILD_NUMBER
                        docker push $IMAGE_NAME:latest
                    '''
                }}
            }}
        }}

        stage('Deploy') {{
            when {{ branch 'main' }}
            input {{
                message "Deploy to production?"
                ok "Deploy"
            }}
            steps {{
                container('kubectl') {{
                    sh '''
                        kubectl set image deployment/{project} app=$IMAGE_NAME:$BUILD_NUMBER -n production
                        kubectl rollout status deployment/{project} -n production --timeout=5m
                    '''
                }}
            }}
        }}
    }}

    post {{
        failure {{
            emailext body: "Build $BUILD_NUMBER failed.", to: '${{DEFAULT_RECIPIENTS}}'
        }}
    }}
}}
"""


def _cicd_azure_devops(provider: str, project: str) -> str:
    return f"""\
# Azure DevOps Pipeline for {project} on {provider.upper()}

trigger:
  branches:
    include: [main, develop]

pr:
  branches:
    include: [main]

variables:
  IMAGE_NAME: $(containerRegistry)/{project}
  TAG: $(Build.SourceBranchName)-$(Build.BuildId)

stages:
  - stage: Test
    displayName: Test
    jobs:
      - job: UnitTests
        pool:
          vmImage: ubuntu-latest
        steps:
          - task: NodeTool@0
            inputs:
              versionSpec: '20.x'
          - script: npm ci && npm test -- --coverage
            displayName: Run tests

  - stage: Build
    displayName: Build & Push
    condition: and(succeeded(), eq(variables['Build.SourceBranch'], 'refs/heads/main'))
    jobs:
      - job: DockerBuild
        pool:
          vmImage: ubuntu-latest
        steps:
          - task: Docker@2
            displayName: Build and push image
            inputs:
              command: buildAndPush
              repository: {project}
              dockerfile: Dockerfile
              containerRegistry: containerRegistryServiceConnection
              tags: |
                $(TAG)
                latest

  - stage: Deploy
    displayName: Deploy to Production
    dependsOn: Build
    condition: succeeded()
    jobs:
      - deployment: DeployProd
        environment: production
        pool:
          vmImage: ubuntu-latest
        strategy:
          runOnce:
            deploy:
              steps:
                - task: KubernetesManifest@1
                  inputs:
                    action: deploy
                    namespace: production
                    manifests: k8s/*.yaml
                    containers: $(IMAGE_NAME):$(TAG)
"""


# ──────────────────────────────────────────────────────────────────────────────
# Kubernetes manifests
# ──────────────────────────────────────────────────────────────────────────────

def _k8s_manifests(project: str, include_monitoring: bool) -> str:
    monitoring_block = (
        "---\n"
        "apiVersion: monitoring.coreos.com/v1\n"
        "kind: ServiceMonitor\n"
        "metadata:\n"
        f"  name: {project}\n"
        "  namespace: production\n"
        "spec:\n"
        "  selector:\n"
        "    matchLabels:\n"
        f"      app: {project}\n"
        "  endpoints:\n"
        "    - port: http\n"
        "      path: /metrics\n"
    ) if include_monitoring else ""

    return f"""\
# Kubernetes Manifests for {project}
# Apply: kubectl apply -f k8s-manifests.yaml
---
apiVersion: v1
kind: Namespace
metadata:
  name: production
  labels:
    app: {project}
    env: production
---
apiVersion: v1
kind: ConfigMap
metadata:
  name: {project}-config
  namespace: production
data:
  NODE_ENV: "production"
  LOG_LEVEL: "info"
---
apiVersion: v1
kind: Secret
metadata:
  name: {project}-secrets
  namespace: production
type: Opaque
# Values stored in your secrets manager — mounted at runtime
# Use sealed-secrets or external-secrets-operator in production
stringData:
  DATABASE_URL: "$(DATABASE_URL)"
  REDIS_URL: "$(REDIS_URL)"
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: {project}
  namespace: production
  labels:
    app: {project}
spec:
  replicas: 2
  selector:
    matchLabels:
      app: {project}
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxUnavailable: 0
      maxSurge: 1
  template:
    metadata:
      labels:
        app: {project}
        version: "1.0"
    spec:
      serviceAccountName: {project}
      terminationGracePeriodSeconds: 60
      containers:
        - name: app
          image: your-registry/{project}:latest  # Updated by CI/CD
          imagePullPolicy: Always
          ports:
            - containerPort: 8080
              name: http
          envFrom:
            - configMapRef:
                name: {project}-config
            - secretRef:
                name: {project}-secrets
          resources:
            requests:
              cpu: "100m"
              memory: "128Mi"
            limits:
              cpu: "500m"
              memory: "512Mi"
          livenessProbe:
            httpGet:
              path: /health
              port: 8080
            initialDelaySeconds: 30
            periodSeconds: 10
            failureThreshold: 3
          readinessProbe:
            httpGet:
              path: /ready
              port: 8080
            initialDelaySeconds: 5
            periodSeconds: 5
      topologySpreadConstraints:
        - maxSkew: 1
          topologyKey: topology.kubernetes.io/zone
          whenUnsatisfiable: DoNotSchedule
          labelSelector:
            matchLabels:
              app: {project}
---
apiVersion: v1
kind: ServiceAccount
metadata:
  name: {project}
  namespace: production
---
apiVersion: v1
kind: Service
metadata:
  name: {project}
  namespace: production
  labels:
    app: {project}
spec:
  selector:
    app: {project}
  ports:
    - name: http
      port: 80
      targetPort: 8080
  type: ClusterIP
---
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: {project}
  namespace: production
  annotations:
    nginx.ingress.kubernetes.io/rewrite-target: /
    nginx.ingress.kubernetes.io/ssl-redirect: "true"
    cert-manager.io/cluster-issuer: letsencrypt-prod
spec:
  ingressClassName: nginx
  tls:
    - hosts:
        - app.yourdomain.com
      secretName: {project}-tls
  rules:
    - host: app.yourdomain.com
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: {project}
                port:
                  name: http
---
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: {project}
  namespace: production
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: {project}
  minReplicas: 2
  maxReplicas: 10
  metrics:
    - type: Resource
      resource:
        name: cpu
        target:
          type: Utilization
          averageUtilization: 70
    - type: Resource
      resource:
        name: memory
        target:
          type: Utilization
          averageUtilization: 80
{monitoring_block}"""


# ──────────────────────────────────────────────────────────────────────────────
# Setup script
# ──────────────────────────────────────────────────────────────────────────────

def _setup_script(provider: str, project: str, container_strategy: str) -> str:
    cli_install = {
        "aws":          "# Install AWS CLI v2\ncurl -fsSL https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip -o awscliv2.zip\nunzip awscliv2.zip && sudo ./aws/install\n# Configure: aws configure (enter Access Key + Secret + Region)",
        "azure":        "# Install Azure CLI\ncurl -sL https://aka.ms/InstallAzureCLIDeb | sudo bash\n# Login: az login\n# Set subscription: az account set --subscription <SUBSCRIPTION_ID>",
        "gcp":          "# Install Google Cloud CLI\ncurl -fsSL https://sdk.cloud.google.com | bash\nexec -l $SHELL\n# Login: gcloud auth login\n# Set project: gcloud config set project <PROJECT_ID>",
        "digitalocean": "# Install doctl\ncurl -sL https://github.com/digitalocean/doctl/releases/latest/download/doctl-$(uname -s | tr '[:upper:]' '[:lower:]')-amd64.tar.gz | tar xz\nsudo mv doctl /usr/local/bin/\n# Authenticate: doctl auth init",
        "oracle":       "# Install OCI CLI\nbash -c \"$(curl -fsSL https://raw.githubusercontent.com/oracle/oci-cli/master/scripts/install/install.sh)\"\n# Configure: oci setup config",
        "ibm":          "# Install IBM Cloud CLI\ncurl -fsSL https://clis.cloud.ibm.com/install/linux | sh\n# Login: ibmcloud login",
        "linode":       "# Install Linode CLI\npip3 install linode-cli --upgrade\n# Configure: linode-cli configure",
    }

    k8s_setup = {
        "aws":          f"aws eks update-kubeconfig --name {project}-cluster --region us-east-1",
        "azure":        f"az aks get-credentials --resource-group {project}-rg --name {project}-aks",
        "gcp":          f"gcloud container clusters get-credentials {project}-gke --region us-central1",
        "digitalocean": f"doctl kubernetes cluster kubeconfig save {project}-k8s",
        "oracle":       f"oci ce cluster create-kubeconfig --cluster-id <CLUSTER_OCID> --file ~/.kube/config",
        "ibm":          f"ibmcloud ks cluster config --cluster {project}-iks",
        "linode":       f"linode-cli lke kubeconfig-view <CLUSTER_ID> | base64 -d > ~/.kube/config",
    }

    return f"""\
#!/usr/bin/env bash
# Setup script for {project} on {provider.upper()}
# Run: chmod +x setup.sh && ./setup.sh
set -euo pipefail

PROJECT_NAME="{project}"
PROVIDER="{provider}"

echo "╔══════════════════════════════════════════╗"
echo "║  Setting up $PROJECT_NAME on $PROVIDER  "
echo "╚══════════════════════════════════════════╝"

# ── Prerequisites ─────────────────────────────────────────────────────────────
command -v terraform &>/dev/null || {{ echo "ERROR: terraform not found"; exit 1; }}
command -v kubectl   &>/dev/null || {{ echo "ERROR: kubectl not found";   exit 1; }}
command -v docker    &>/dev/null || {{ echo "ERROR: docker not found";    exit 1; }}

echo ""
echo ">>> Step 1: Install provider CLI"
{cli_install.get(provider, "# Install your provider CLI manually")}

echo ""
echo ">>> Step 2: Initialize Terraform"
cd terraform/
terraform init
terraform validate
terraform plan -out=tfplan

read -p "Apply Terraform changes? (yes/no): " confirm
if [[ "$confirm" == "yes" ]]; then
  terraform apply tfplan
else
  echo "Terraform apply skipped."
  exit 0
fi

echo ""
echo ">>> Step 3: Configure kubectl"
{k8s_setup.get(provider, "# Configure kubectl for your cluster")}
kubectl cluster-info

echo ""
echo ">>> Step 4: Install cluster add-ons"
# cert-manager (TLS certificates)
kubectl apply -f https://github.com/cert-manager/cert-manager/releases/latest/download/cert-manager.yaml
kubectl wait --for=condition=Available deployment --all -n cert-manager --timeout=2m

# NGINX Ingress Controller
kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/controller-v1.9.4/deploy/static/provider/cloud/deploy.yaml

echo ""
echo ">>> Step 5: Deploy application"
kubectl apply -f k8s-manifests.yaml
kubectl rollout status deployment/{project} -n production --timeout=5m

echo ""
echo "✅ Setup complete! Your app should be available at your configured domain."
echo "   Run: kubectl get svc -n production"
"""


# ──────────────────────────────────────────────────────────────────────────────
# Public entry point
# ──────────────────────────────────────────────────────────────────────────────

def generate_scripts(req: ScriptRequest) -> ScriptGenerationResult:
    p       = req.selected_provider
    project = req.project_name.lower().replace(" ", "-")
    svcs    = [s.lower() for s in (req.services or [])]

    scripts: list[GeneratedScript] = []

    # ── Terraform ────────────────────────────────────────────────────────────
    main_tf = (
        _tf_provider_block(p, project)
        + "\n"
        + _tf_networking(p, project)
        + "\n"
        + _tf_compute(p, project, req.nfr.container_strategy)
        + "\n"
        + _tf_services(p, project, svcs)
    )
    scripts.append(GeneratedScript(
        filename="terraform/main.tf",
        language="hcl",
        category="terraform",
        description="Provider config, networking, compute cluster, and core managed services",
        content=main_tf,
    ))
    scripts.append(GeneratedScript(
        filename="terraform/variables.tf",
        language="hcl",
        category="terraform",
        description="All configurable input variables with defaults",
        content=_tf_variables(p, project),
    ))
    scripts.append(GeneratedScript(
        filename="terraform/outputs.tf",
        language="hcl",
        category="terraform",
        description="Key output values (endpoints, connection strings)",
        content=_tf_outputs(p),
    ))

    # ── CI/CD ─────────────────────────────────────────────────────────────────
    cicd_tool = req.nfr.ci_cd_tool
    if cicd_tool == "github_actions":
        scripts.append(GeneratedScript(
            filename=".github/workflows/deploy.yml",
            language="yaml",
            category="ci_cd",
            description="GitHub Actions: test → build Docker image → deploy to K8s",
            content=_cicd_github_actions(p, project),
        ))
    elif cicd_tool == "gitlab_ci":
        scripts.append(GeneratedScript(
            filename=".gitlab-ci.yml",
            language="yaml",
            category="ci_cd",
            description="GitLab CI/CD: test → build → deploy pipeline",
            content=_cicd_gitlab(p, project),
        ))
    elif cicd_tool == "jenkins":
        scripts.append(GeneratedScript(
            filename="Jenkinsfile",
            language="groovy",
            category="ci_cd",
            description="Jenkins declarative pipeline with Docker + K8s deploy",
            content=_cicd_jenkins(p, project),
        ))
    elif cicd_tool == "azure_devops":
        scripts.append(GeneratedScript(
            filename="azure-pipelines.yml",
            language="yaml",
            category="ci_cd",
            description="Azure DevOps: multi-stage pipeline with production gate",
            content=_cicd_azure_devops(p, project),
        ))
    else:
        # Default to GitHub Actions for unknown tools
        scripts.append(GeneratedScript(
            filename=".github/workflows/deploy.yml",
            language="yaml",
            category="ci_cd",
            description="GitHub Actions: test → build → deploy (adapt for your CI tool)",
            content=_cicd_github_actions(p, project),
        ))

    # ── Kubernetes manifests ──────────────────────────────────────────────────
    if req.nfr.container_strategy == "kubernetes":
        scripts.append(GeneratedScript(
            filename="k8s-manifests.yaml",
            language="yaml",
            category="kubernetes",
            description="Namespace, Deployment (rolling update), Service, Ingress + HPA",
            content=_k8s_manifests(project, req.include_monitoring),
        ))

    # ── Setup script ──────────────────────────────────────────────────────────
    scripts.append(GeneratedScript(
        filename="scripts/setup.sh",
        language="bash",
        category="setup",
        description="Bootstrap script: CLI install → Terraform apply → kubectl configure → deploy",
        content=_setup_script(p, project, req.nfr.container_strategy),
    ))

    return ScriptGenerationResult(
        project_name=project,
        provider=p,
        iac_tool=req.nfr.iac_tool,
        ci_cd_tool=req.nfr.ci_cd_tool,
        scripts=scripts,
        setup_instructions=[
            f"1. cd into this project and run: chmod +x scripts/setup.sh",
            f"2. Install Terraform (>= 1.6): https://developer.hashicorp.com/terraform/install",
            f"3. Install kubectl: https://kubernetes.io/docs/tasks/tools/",
            f"4. Configure credentials for {p.upper()} (see scripts/setup.sh comments)",
            f"5. Review terraform/variables.tf and set your values in terraform.tfvars",
            f"6. Run: ./scripts/setup.sh",
            f"7. Add required secrets to your CI/CD system (see workflow file comments)",
        ],
    )
