provider "aws" {
  region = "us-east-1"  # Région standard des Labs
}

# Création du Bucket S3 (Le Lac)
resource "aws_s3_bucket" "mon_lac_de_donnees" {
  bucket_prefix = "projet-jardin-data-"  # Le début du nom (la fin sera aléatoire)
  force_destroy = true  # Important pour le Lab : permet de supprimer même s'il est plein

  tags = {
    Name        = "DataLake"
    Environment = "StudentLab"
  }
}

# Afficher le nom du bucket à la fin
output "nom_du_data_lake" {
  value = aws_s3_bucket.mon_lac_de_donnees.bucket
}
