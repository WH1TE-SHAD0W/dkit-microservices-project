resource "random_pet" "rg_name" {
  prefix = var.resource_group_name_prefix
}

resource "azurerm_resource_group" "rg" {
  location = var.resource_group_location
  name     = random_pet.rg_name.id
}

resource "random_pet" "azurerm_kubernetes_cluster_name" {
  prefix = "cluster"
}

resource "random_pet" "azurerm_kubernetes_cluster_dns_prefix" {
  prefix = "dns"
}
#
# resource "azurerm_public_ip" "external_lb_ip" {
#   location                = azurerm_resource_group.rg.location
#   name                    = "az-k8s-lb-ip"
#   resource_group_name     = azurerm_resource_group.rg.name
#   allocation_method       = "Static"
#   idle_timeout_in_minutes = 30
#   sku                     = "Standard"
# }
#
# resource "azurerm_virtual_network" "vnet" {
#   address_space = ["10.0.0.0/16"]
#   location            = azurerm_resource_group.rg.location
#   name                = "az-k8s-vnet"
#   resource_group_name = azurerm_resource_group.rg.name
# }
#
# resource "azurerm_subnet" "lb-subnet" {
#   address_prefixes = ["10.0.1.0/24"]
#   name                 = "az-k8s-subnet-lb"
#   resource_group_name  = azurerm_resource_group.rg.name
#   virtual_network_name = azurerm_virtual_network.vnet.name
# }
#
# resource "azurerm_lb" "external_lb" {
#   location            = azurerm_resource_group.rg.location
#   name                = "az-k8s-lb"
#   resource_group_name = azurerm_resource_group.rg.name
#   frontend_ip_configuration {
#     name = "az-k8s-lb-ip"
#     public_ip_address_id = azurerm_public_ip.external_lb_ip.id
#   }
#   sku = "Standard"
# }
#
# resource "azurerm_lb_backend_address_pool" "external-lb-backend-pool" {
#   loadbalancer_id = azurerm_lb.external_lb.id
#   name            = "az-k8s-lb-backend-pool"
# }
#
# resource "azurerm_lb_backend_address_pool_address" "backend_pool_address" {
#   backend_address_pool_id = azurerm_lb_backend_address_pool.external-lb-backend-pool.id
#   name                    = "external-lb-backend-pool-address"
#   virtual_network_id = azurerm_virtual_network.vnet.id
#   ip_address             = "10.0.52.54"
# }
#
# resource "azurerm_lb_probe" "external_lb_probe" {
#   name                = "az-k8s-lb-probe"
#   loadbalancer_id     = azurerm_lb.external_lb.id
#   protocol            = "Http"
#   port                = 80
#   request_path        = "/"
#   interval_in_seconds = 15
#   number_of_probes    = 2
# }
#
# resource "azurerm_lb_rule" "external-lb-rule" {
#   backend_port                   = 80
#   frontend_ip_configuration_name = azurerm_lb.external_lb.frontend_ip_configuration[0].name
#   frontend_port                  = 80
#   loadbalancer_id                = azurerm_lb.external_lb.id
#   name                           = "az-k8s-lb-rule"
#   protocol                       = "Tcp"
#   probe_id = azurerm_lb_probe.external_lb_probe.id
#   backend_address_pool_ids      = [azurerm_lb_backend_address_pool.external-lb-backend-pool.id]
#   depends_on = [azurerm_lb.external_lb]
# }

resource "azurerm_kubernetes_cluster" "k8s" {
  location            = azurerm_resource_group.rg.location
  name                = random_pet.azurerm_kubernetes_cluster_name.id
  resource_group_name = azurerm_resource_group.rg.name
  dns_prefix          = random_pet.azurerm_kubernetes_cluster_dns_prefix.id

  identity {
    type = "SystemAssigned"
  }

  default_node_pool {
    name       = "agentpool"
    vm_size    = "Standard_D2_v2"
    node_count = var.node_count
  }
  linux_profile {
    admin_username = var.username

    ssh_key {
      key_data = azapi_resource_action.ssh_public_key_gen.output.publicKey
    }
  }
  network_profile {
    network_plugin    = "kubenet"
    load_balancer_sku = "standard"
  }
}

data "kustomization_build" "manifests" {
  path = "${path.module}/../deployment/prod"
}

resource "kustomization_resource" "p0" {
  for_each = data.kustomization_build.manifests.ids_prio[0]
  manifest = data.kustomization_build.manifests.manifests[each.value]
}

resource "kustomization_resource" "p1" {
  for_each   = data.kustomization_build.manifests.ids_prio[1]
  manifest   = data.kustomization_build.manifests.manifests[each.value]
  depends_on = [kustomization_resource.p0]
}

resource "kustomization_resource" "p2" {
  for_each   = data.kustomization_build.manifests.ids_prio[2]
  manifest   = data.kustomization_build.manifests.manifests[each.value]
  depends_on = [kustomization_resource.p1]
}
