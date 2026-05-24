/*
# ============================================================
# VPC A — Source GitLab (webhook emitter)
# Commented out — using GitLab SaaS instead of self-hosted
# ============================================================

resource "aws_vpc" "vpc_a" {
  cidr_block           = "10.0.0.0/16"
  enable_dns_support   = true
  enable_dns_hostnames = true

  tags = {
    Name    = "issueSync-vpc-a"
    Project = "issueSync"
    Role    = "source-gitlab"
  }
}

resource "aws_subnet" "vpc_a_public" {
  vpc_id                  = aws_vpc.vpc_a.id
  cidr_block              = "10.0.1.0/24"
  availability_zone       = "eu-north-1a"
  map_public_ip_on_launch = true

  tags = {
    Name    = "issueSync-vpc-a-public"
    Project = "issueSync"
  }
}

resource "aws_internet_gateway" "vpc_a_igw" {
  vpc_id = aws_vpc.vpc_a.id

  tags = {
    Name    = "issueSync-vpc-a-igw"
    Project = "issueSync"
  }
}

resource "aws_route_table" "vpc_a_public_rt" {
  vpc_id = aws_vpc.vpc_a.id

  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.vpc_a_igw.id
  }

  tags = {
    Name    = "issueSync-vpc-a-public-rt"
    Project = "issueSync"
  }
}

resource "aws_route_table_association" "vpc_a_public_rta" {
  subnet_id      = aws_subnet.vpc_a_public.id
  route_table_id = aws_route_table.vpc_a_public_rt.id
}

resource "aws_security_group" "vpc_a_gitlab_sg" {
  name        = "issueSync-vpc-a-gitlab-sg"
  description = "Allow HTTP and SSH inbound; all outbound"
  vpc_id      = aws_vpc.vpc_a.id

  ingress {
    description = "HTTP"
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  ingress {
    description = "SSH"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name    = "issueSync-vpc-a-gitlab-sg"
    Project = "issueSync"
  }
}

resource "aws_key_pair" "vpc_a_keypair" {
  key_name   = "issueSync-vpc-a-keypair"
  public_key = var.ssh_public_key
}

# Latest Amazon Linux 2023 AMI in eu-north-1
data "aws_ami" "amazon_linux_2023" {
  most_recent = true
  owners      = ["amazon"]

  filter {
    name   = "name"
    values = ["al2023-ami-*-x86_64"]
  }

  filter {
    name   = "architecture"
    values = ["x86_64"]
  }

  filter {
    name   = "virtualization-type"
    values = ["hvm"]
  }
}

resource "aws_instance" "source_gitlab" {
  ami                    = data.aws_ami.amazon_linux_2023.id
  instance_type          = "t3.medium"
  subnet_id              = aws_subnet.vpc_a_public.id
  vpc_security_group_ids = [aws_security_group.vpc_a_gitlab_sg.id]
  key_name               = aws_key_pair.vpc_a_keypair.key_name

  root_block_device {
    volume_size = 30
    volume_type = "gp3"
  }

  tags = {
    Name    = "issueSync-source-gitlab"
    Project = "issueSync"
    Role    = "source-gitlab"
  }
}
*/
