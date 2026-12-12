/*M!999999\- enable the sandbox mode */ 
-- MariaDB dump 10.19  Distrib 10.5.29-MariaDB, for debian-linux-gnu (aarch64)
--
-- Host: localhost    Database: imv_t
-- ------------------------------------------------------
-- Server version	10.5.29-MariaDB-0+deb11u1

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

--
-- Table structure for table `auth_group`
--

DROP TABLE IF EXISTS `auth_group`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_group` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `name` varchar(150) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `name` (`name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `auth_group`
--

LOCK TABLES `auth_group` WRITE;
/*!40000 ALTER TABLE `auth_group` DISABLE KEYS */;
/*!40000 ALTER TABLE `auth_group` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `auth_group_permissions`
--

DROP TABLE IF EXISTS `auth_group_permissions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_group_permissions` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `group_id` int(11) NOT NULL,
  `permission_id` int(11) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_group_permissions_group_id_permission_id_0cd325b0_uniq` (`group_id`,`permission_id`),
  KEY `auth_group_permissio_permission_id_84c5c92e_fk_auth_perm` (`permission_id`),
  CONSTRAINT `auth_group_permissio_permission_id_84c5c92e_fk_auth_perm` FOREIGN KEY (`permission_id`) REFERENCES `auth_permission` (`id`),
  CONSTRAINT `auth_group_permissions_group_id_b120cbf9_fk_auth_group_id` FOREIGN KEY (`group_id`) REFERENCES `auth_group` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `auth_group_permissions`
--

LOCK TABLES `auth_group_permissions` WRITE;
/*!40000 ALTER TABLE `auth_group_permissions` DISABLE KEYS */;
/*!40000 ALTER TABLE `auth_group_permissions` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `auth_permission`
--

DROP TABLE IF EXISTS `auth_permission`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_permission` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `name` varchar(255) NOT NULL,
  `content_type_id` int(11) NOT NULL,
  `codename` varchar(100) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_permission_content_type_id_codename_01ab375a_uniq` (`content_type_id`,`codename`),
  CONSTRAINT `auth_permission_content_type_id_2f476e4b_fk_django_co` FOREIGN KEY (`content_type_id`) REFERENCES `django_content_type` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=61 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `auth_permission`
--

LOCK TABLES `auth_permission` WRITE;
/*!40000 ALTER TABLE `auth_permission` DISABLE KEYS */;
INSERT INTO `auth_permission` VALUES (1,'Can add log entry',1,'add_logentry'),(2,'Can change log entry',1,'change_logentry'),(3,'Can delete log entry',1,'delete_logentry'),(4,'Can view log entry',1,'view_logentry'),(5,'Can add permission',2,'add_permission'),(6,'Can change permission',2,'change_permission'),(7,'Can delete permission',2,'delete_permission'),(8,'Can view permission',2,'view_permission'),(9,'Can add group',3,'add_group'),(10,'Can change group',3,'change_group'),(11,'Can delete group',3,'delete_group'),(12,'Can view group',3,'view_group'),(13,'Can add user',4,'add_user'),(14,'Can change user',4,'change_user'),(15,'Can delete user',4,'delete_user'),(16,'Can view user',4,'view_user'),(17,'Can add content type',5,'add_contenttype'),(18,'Can change content type',5,'change_contenttype'),(19,'Can delete content type',5,'delete_contenttype'),(20,'Can view content type',5,'view_contenttype'),(21,'Can add session',6,'add_session'),(22,'Can change session',6,'change_session'),(23,'Can delete session',6,'delete_session'),(24,'Can view session',6,'view_session'),(25,'Can add destino',7,'add_destino'),(26,'Can change destino',7,'change_destino'),(27,'Can delete destino',7,'delete_destino'),(28,'Can view destino',7,'view_destino'),(29,'Can add evento',8,'add_evento'),(30,'Can change evento',8,'change_evento'),(31,'Can delete evento',8,'delete_evento'),(32,'Can view evento',8,'view_evento'),(33,'Can add patologia',9,'add_patologia'),(34,'Can change patologia',9,'change_patologia'),(35,'Can delete patologia',9,'delete_patologia'),(36,'Can view patologia',9,'view_patologia'),(37,'Can add psa',10,'add_psa'),(38,'Can change psa',10,'change_psa'),(39,'Can delete psa',10,'delete_psa'),(40,'Can view psa',10,'view_psa'),(41,'Can add roll',11,'add_roll'),(42,'Can change roll',11,'change_roll'),(43,'Can delete roll',11,'delete_roll'),(44,'Can view roll',11,'view_roll'),(45,'Can add tarjeta',12,'add_tarjeta'),(46,'Can change tarjeta',12,'change_tarjeta'),(47,'Can delete tarjeta',12,'delete_tarjeta'),(48,'Can view tarjeta',12,'view_tarjeta'),(49,'Can add historial',13,'add_historial'),(50,'Can change historial',13,'change_historial'),(51,'Can delete historial',13,'delete_historial'),(52,'Can view historial',13,'view_historial'),(53,'Can add Token',14,'add_token'),(54,'Can change Token',14,'change_token'),(55,'Can delete Token',14,'delete_token'),(56,'Can view Token',14,'view_token'),(57,'Can add token',15,'add_tokenproxy'),(58,'Can change token',15,'change_tokenproxy'),(59,'Can delete token',15,'delete_tokenproxy'),(60,'Can view token',15,'view_tokenproxy');
/*!40000 ALTER TABLE `auth_permission` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `auth_user`
--

DROP TABLE IF EXISTS `auth_user`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_user` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `password` varchar(128) NOT NULL,
  `last_login` datetime(6) DEFAULT NULL,
  `is_superuser` tinyint(1) NOT NULL,
  `username` varchar(150) NOT NULL,
  `first_name` varchar(150) NOT NULL,
  `last_name` varchar(150) NOT NULL,
  `email` varchar(254) NOT NULL,
  `is_staff` tinyint(1) NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `date_joined` datetime(6) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `username` (`username`)
) ENGINE=InnoDB AUTO_INCREMENT=3 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `auth_user`
--

LOCK TABLES `auth_user` WRITE;
/*!40000 ALTER TABLE `auth_user` DISABLE KEYS */;
INSERT INTO `auth_user` VALUES (1,'pbkdf2_sha256$600000$AscvMnYpUuujwMZ25kA2hp$yWF4ZppSPzW6vjOVpUDlylP+3+Hmw3WMjxAe3gTP/wo=','2026-04-25 05:38:34.662119',1,'pmota','','','ortack@hotmail.com',1,1,'2025-01-22 10:22:24.759786'),(2,'pbkdf2_sha256$600000$9zAfRJiieY3FE9XnNIADHy$VtwbGxnoKqJNQx885HTgU6ZBtRwLd4J/x8b0xXt0jmQ=','2025-09-16 10:23:21.979527',0,'joserra','','','',0,1,'2025-01-22 12:16:54.000000');
/*!40000 ALTER TABLE `auth_user` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `auth_user_groups`
--

DROP TABLE IF EXISTS `auth_user_groups`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_user_groups` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `user_id` int(11) NOT NULL,
  `group_id` int(11) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_user_groups_user_id_group_id_94350c0c_uniq` (`user_id`,`group_id`),
  KEY `auth_user_groups_group_id_97559544_fk_auth_group_id` (`group_id`),
  CONSTRAINT `auth_user_groups_group_id_97559544_fk_auth_group_id` FOREIGN KEY (`group_id`) REFERENCES `auth_group` (`id`),
  CONSTRAINT `auth_user_groups_user_id_6a12ed8b_fk_auth_user_id` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `auth_user_groups`
--

LOCK TABLES `auth_user_groups` WRITE;
/*!40000 ALTER TABLE `auth_user_groups` DISABLE KEYS */;
/*!40000 ALTER TABLE `auth_user_groups` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `auth_user_user_permissions`
--

DROP TABLE IF EXISTS `auth_user_user_permissions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_user_user_permissions` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `user_id` int(11) NOT NULL,
  `permission_id` int(11) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_user_user_permissions_user_id_permission_id_14a6b632_uniq` (`user_id`,`permission_id`),
  KEY `auth_user_user_permi_permission_id_1fbb5f2c_fk_auth_perm` (`permission_id`),
  CONSTRAINT `auth_user_user_permi_permission_id_1fbb5f2c_fk_auth_perm` FOREIGN KEY (`permission_id`) REFERENCES `auth_permission` (`id`),
  CONSTRAINT `auth_user_user_permissions_user_id_a95ead1b_fk_auth_user_id` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `auth_user_user_permissions`
--

LOCK TABLES `auth_user_user_permissions` WRITE;
/*!40000 ALTER TABLE `auth_user_user_permissions` DISABLE KEYS */;
/*!40000 ALTER TABLE `auth_user_user_permissions` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `authtoken_token`
--

DROP TABLE IF EXISTS `authtoken_token`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `authtoken_token` (
  `key` varchar(40) NOT NULL,
  `created` datetime(6) NOT NULL,
  `user_id` int(11) NOT NULL,
  PRIMARY KEY (`key`),
  UNIQUE KEY `user_id` (`user_id`),
  CONSTRAINT `authtoken_token_user_id_35299eff_fk_auth_user_id` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `authtoken_token`
--

LOCK TABLES `authtoken_token` WRITE;
/*!40000 ALTER TABLE `authtoken_token` DISABLE KEYS */;
/*!40000 ALTER TABLE `authtoken_token` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `django_admin_log`
--

DROP TABLE IF EXISTS `django_admin_log`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `django_admin_log` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `action_time` datetime(6) NOT NULL,
  `object_id` longtext DEFAULT NULL,
  `object_repr` varchar(200) NOT NULL,
  `action_flag` smallint(5) unsigned NOT NULL CHECK (`action_flag` >= 0),
  `change_message` longtext NOT NULL,
  `content_type_id` int(11) DEFAULT NULL,
  `user_id` int(11) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `django_admin_log_content_type_id_c4bce8eb_fk_django_co` (`content_type_id`),
  KEY `django_admin_log_user_id_c564eba6_fk_auth_user_id` (`user_id`),
  CONSTRAINT `django_admin_log_content_type_id_c4bce8eb_fk_django_co` FOREIGN KEY (`content_type_id`) REFERENCES `django_content_type` (`id`),
  CONSTRAINT `django_admin_log_user_id_c564eba6_fk_auth_user_id` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=63 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `django_admin_log`
--

LOCK TABLES `django_admin_log` WRITE;
/*!40000 ALTER TABLE `django_admin_log` DISABLE KEYS */;
INSERT INTO `django_admin_log` VALUES (1,'2025-01-22 12:11:39.546601','1','Prueba',1,'[{\"added\": {}}]',8,1),(2,'2025-01-22 12:13:52.058040','1','primer interviniente',1,'[{\"added\": {}}]',11,1),(3,'2025-01-22 12:14:00.566690','2','psa entrada',1,'[{\"added\": {}}]',11,1),(4,'2025-01-22 12:14:06.333662','3','psa salida',1,'[{\"added\": {}}]',11,1),(5,'2025-01-22 12:14:15.477500','4','control vehiculos',1,'[{\"added\": {}}]',11,1),(6,'2025-01-22 12:15:43.122993','1','psa 1',1,'[{\"added\": {}}]',10,1),(7,'2025-01-22 12:16:04.739088','1','Prueba SUMMA',2,'[{\"changed\": {\"fields\": [\"Nombre\", \"Descripcion\"]}}]',8,1),(8,'2025-01-22 12:16:55.486184','2','joserra',1,'[{\"added\": {}}]',4,1),(9,'2025-01-22 12:17:04.716560','2','joserra',2,'[]',4,1),(10,'2025-09-16 10:27:46.269550','1','Hospital Asociado Universitario Guadarrama',1,'[{\"added\": {}}]',7,1),(11,'2025-09-16 10:27:57.577840','2','Hospital Central de la Cruz Roja San José y Santa Adela',1,'[{\"added\": {}}]',7,1),(12,'2025-09-16 10:28:01.124956','3','Hospital Central de la Defensa \"Gómez Ulla\"',1,'[{\"added\": {}}]',7,1),(13,'2025-09-16 10:28:08.428993','4','Hospital Clínico San Carlos',1,'[{\"added\": {}}]',7,1),(14,'2025-09-16 10:28:18.777039','5','Hospital Dr. Rodriguez Lafora',1,'[{\"added\": {}}]',7,1),(15,'2025-09-16 10:28:26.743273','6','Hospital El Escorial',1,'[{\"added\": {}}]',7,1),(16,'2025-09-16 10:28:29.081998','7','Hospital de Emergencias Enfermera Isabel Zendal',1,'[{\"added\": {}}]',7,1),(17,'2025-09-16 10:28:37.663436','8','Hospital Universitario Fundación Jiménez Díaz',1,'[{\"added\": {}}]',7,1),(18,'2025-09-16 10:28:44.715290','9','Hospital General Universitario Gregorio Marañón',1,'[{\"added\": {}}]',7,1),(19,'2025-09-16 10:28:50.868558','10','Hospital Universitario General de Villalba',1,'[{\"added\": {}}]',7,1),(20,'2025-09-16 10:28:56.403341','11','Hospital Infantil Universitario Niño Jesús',1,'[{\"added\": {}}]',7,1),(21,'2025-09-16 10:29:02.189153','12','Hospital La Fuenfría',1,'[{\"added\": {}}]',7,1),(22,'2025-09-16 10:29:08.455957','13','Hospital Universitario 12 de Octubre',1,'[{\"added\": {}}]',7,1),(23,'2025-09-16 10:29:17.052602','14','Hospital Universitario de Fuenlabrada',1,'[{\"added\": {}}]',7,1),(24,'2025-09-16 10:29:19.547059','15','Hospital Universitario de Getafe',1,'[{\"added\": {}}]',7,1),(25,'2025-09-16 10:29:25.261367','16','Hospital Universitario de La Princesa',1,'[{\"added\": {}}]',7,1),(26,'2025-09-16 10:29:31.833334','17','Hospital Universitario de Móstoles',1,'[{\"added\": {}}]',7,1),(27,'2025-09-16 10:29:37.267515','18','Hospital Universitario de Torrejón',1,'[{\"added\": {}}]',7,1),(28,'2025-09-16 10:29:43.088881','19','Hospital Universitario del Henares',1,'[{\"added\": {}}]',7,1),(29,'2025-09-16 10:29:48.990362','20','Hospital Universitario del Sureste',1,'[{\"added\": {}}]',7,1),(30,'2025-09-16 10:29:53.985128','21','Hospital Universitario del Tajo',1,'[{\"added\": {}}]',7,1),(31,'2025-09-16 10:29:59.795866','22','Hospital Universitario Fundación Alcorcón',1,'[{\"added\": {}}]',7,1),(32,'2025-09-16 10:30:22.328951','23','Hospital Universitario Infanta Cristina',1,'[{\"added\": {}}]',7,1),(33,'2025-09-16 10:30:27.293972','24','Hospital Universitario Infanta Elena',1,'[{\"added\": {}}]',7,1),(34,'2025-09-16 10:30:34.114981','25','Hospital Universitario Infanta Leonor',1,'[{\"added\": {}}]',7,1),(35,'2025-09-16 10:30:45.953428','26','Hospital Virgen de la Torre',1,'[{\"added\": {}}]',7,1),(36,'2025-09-16 10:30:57.225960','27','Hospital Universitario Infanta Sofía',1,'[{\"added\": {}}]',7,1),(37,'2025-09-16 10:31:03.225620','28','Hospital Universitario José Germain',1,'[{\"added\": {}}]',7,1),(38,'2025-09-16 10:31:12.292087','29','Hospital Universitario La Paz',1,'[{\"added\": {}}]',7,1),(39,'2025-09-16 10:31:18.509570','30','Hospital Carlos III',1,'[{\"added\": {}}]',7,1),(40,'2025-09-16 10:31:25.186413','31','Hospital Cantoblanco',1,'[{\"added\": {}}]',7,1),(41,'2025-09-16 10:31:31.885892','32','Hospital Universitario Príncipe de Asturias',1,'[{\"added\": {}}]',7,1),(42,'2025-09-16 10:31:39.521908','33','Hospital Universitario Puerta de Hierro Majadahonda',1,'[{\"added\": {}}]',7,1),(43,'2025-09-16 10:31:46.466803','34','Hospital Universitario Ramón y Cajal',1,'[{\"added\": {}}]',7,1),(44,'2025-09-16 10:31:53.231756','35','Hospital Universitario Rey Juan Carlos',1,'[{\"added\": {}}]',7,1),(45,'2025-09-16 10:31:59.121143','36','Hospital Universitario Santa Cristina',1,'[{\"added\": {}}]',7,1),(46,'2025-09-16 10:32:06.550313','37','Hospital Universitario Severo Ochoa',1,'[{\"added\": {}}]',7,1),(47,'2025-09-16 10:32:14.259597','38','Hospital Asociado Universitario Virgen de la Poveda',1,'[{\"added\": {}}]',7,1),(48,'2025-09-16 10:33:49.949754','2','2',2,'[{\"changed\": {\"fields\": [\"Latitud\", \"Longitud\"]}}]',12,1),(49,'2025-09-16 10:45:44.969603','2','2',2,'[{\"changed\": {\"fields\": [\"Latitud\", \"Longitud\"]}}]',12,1),(50,'2025-09-16 10:46:25.567031','2','2',2,'[{\"changed\": {\"fields\": [\"Longitud\"]}}]',12,1),(51,'2025-09-16 10:47:06.077366','1','1',2,'[{\"changed\": {\"fields\": [\"Latitud\", \"Longitud\"]}}]',12,1),(52,'2025-09-16 10:47:29.502987','1','1',2,'[{\"changed\": {\"fields\": [\"Longitud\"]}}]',12,1),(53,'2025-09-16 10:47:55.803709','1','1',2,'[{\"changed\": {\"fields\": [\"Longitud\"]}}]',12,1),(54,'2025-09-16 10:48:27.810774','2','2',2,'[{\"changed\": {\"fields\": [\"Latitud\", \"Longitud\"]}}]',12,1),(55,'2025-09-16 10:48:50.846321','2','2',2,'[{\"changed\": {\"fields\": [\"Latitud\"]}}]',12,1),(56,'2025-09-16 10:49:10.422585','2','2',2,'[{\"changed\": {\"fields\": [\"Latitud\"]}}]',12,1),(57,'2025-09-16 11:00:54.384048','1','Traumatismo',1,'[{\"added\": {}}]',9,1),(58,'2025-09-16 11:01:00.009676','2','Cardiaca',1,'[{\"added\": {}}]',9,1),(59,'2025-09-16 11:15:59.710444','2','2',2,'[{\"changed\": {\"fields\": [\"Latitud\", \"Longitud\"]}}]',12,1),(60,'2025-09-16 11:16:31.738924','2','2',2,'[{\"changed\": {\"fields\": [\"Latitud\"]}}]',12,1),(61,'2025-09-16 11:17:02.817519','2','2',2,'[{\"changed\": {\"fields\": [\"Latitud\"]}}]',12,1),(62,'2026-01-26 10:37:47.902001','1','pmota',2,'[{\"changed\": {\"fields\": [\"password\"]}}]',4,1);
/*!40000 ALTER TABLE `django_admin_log` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `django_content_type`
--

DROP TABLE IF EXISTS `django_content_type`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `django_content_type` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `app_label` varchar(100) NOT NULL,
  `model` varchar(100) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `django_content_type_app_label_model_76bd3d3b_uniq` (`app_label`,`model`)
) ENGINE=InnoDB AUTO_INCREMENT=16 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `django_content_type`
--

LOCK TABLES `django_content_type` WRITE;
/*!40000 ALTER TABLE `django_content_type` DISABLE KEYS */;
INSERT INTO `django_content_type` VALUES (1,'admin','logentry'),(3,'auth','group'),(2,'auth','permission'),(4,'auth','user'),(14,'authtoken','token'),(15,'authtoken','tokenproxy'),(5,'contenttypes','contenttype'),(6,'sessions','session'),(7,'tarjetas','destino'),(8,'tarjetas','evento'),(13,'tarjetas','historial'),(9,'tarjetas','patologia'),(10,'tarjetas','psa'),(11,'tarjetas','roll'),(12,'tarjetas','tarjeta');
/*!40000 ALTER TABLE `django_content_type` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `django_migrations`
--

DROP TABLE IF EXISTS `django_migrations`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `django_migrations` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `app` varchar(255) NOT NULL,
  `name` varchar(255) NOT NULL,
  `applied` datetime(6) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=24 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `django_migrations`
--

LOCK TABLES `django_migrations` WRITE;
/*!40000 ALTER TABLE `django_migrations` DISABLE KEYS */;
INSERT INTO `django_migrations` VALUES (1,'contenttypes','0001_initial','2025-01-22 10:21:53.236490'),(2,'auth','0001_initial','2025-01-22 10:21:53.953148'),(3,'admin','0001_initial','2025-01-22 10:21:54.123172'),(4,'admin','0002_logentry_remove_auto_add','2025-01-22 10:21:54.144820'),(5,'admin','0003_logentry_add_action_flag_choices','2025-01-22 10:21:54.166566'),(6,'contenttypes','0002_remove_content_type_name','2025-01-22 10:21:54.267758'),(7,'auth','0002_alter_permission_name_max_length','2025-01-22 10:21:54.345514'),(8,'auth','0003_alter_user_email_max_length','2025-01-22 10:21:54.387347'),(9,'auth','0004_alter_user_username_opts','2025-01-22 10:21:54.409185'),(10,'auth','0005_alter_user_last_login_null','2025-01-22 10:21:54.475181'),(11,'auth','0006_require_contenttypes_0002','2025-01-22 10:21:54.480020'),(12,'auth','0007_alter_validators_add_error_messages','2025-01-22 10:21:54.500747'),(13,'auth','0008_alter_user_username_max_length','2025-01-22 10:21:54.532451'),(14,'auth','0009_alter_user_last_name_max_length','2025-01-22 10:21:54.563578'),(15,'auth','0010_alter_group_name_max_length','2025-01-22 10:21:54.596733'),(16,'auth','0011_update_proxy_permissions','2025-01-22 10:21:54.618405'),(17,'auth','0012_alter_user_first_name_max_length','2025-01-22 10:21:54.655942'),(18,'authtoken','0001_initial','2025-01-22 10:21:54.764025'),(19,'authtoken','0002_auto_20160226_1747','2025-01-22 10:21:54.835195'),(20,'authtoken','0003_tokenproxy','2025-01-22 10:21:54.841957'),(21,'sessions','0001_initial','2025-01-22 10:21:54.886532'),(22,'tarjetas','0001_initial','2025-01-22 10:21:55.544056'),(23,'authtoken','0004_alter_tokenproxy_options','2025-01-22 11:47:56.399783');
/*!40000 ALTER TABLE `django_migrations` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `django_session`
--

DROP TABLE IF EXISTS `django_session`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `django_session` (
  `session_key` varchar(40) NOT NULL,
  `session_data` longtext NOT NULL,
  `expire_date` datetime(6) NOT NULL,
  PRIMARY KEY (`session_key`),
  KEY `django_session_expire_date_a5c62663` (`expire_date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `django_session`
--

LOCK TABLES `django_session` WRITE;
/*!40000 ALTER TABLE `django_session` DISABLE KEYS */;
INSERT INTO `django_session` VALUES ('15s9k4c0z7bctjnkxfx7sfzf2t7xdsjq','.eJxVjssKwjAQRX9FspbQxmmauNN9QRDXZSaZ2mpJoA834r-bYkFd3nMf3KeocZ7aeh55qDsv9iIX219G6O4cFsPfMFyjdDFMQ0dyicjVHWUVPffHNfs30OLYprYCAPa2cUbZzCsCKoBya7jcMRJCwsrlzpI2mrV3ZZFpxgYVswEwTRrlB4cpfl9-dBKnYWbCzflSVYfEh9j3iYrXG2kHR0o:1wE4Gy:gLQGUFCzh0E_8q9CBjKCokqTX27KLKC9UGkC5fykVIU','2026-05-02 11:55:40.863004'),('21gtdrya1m9pionnrzik7p0hxfl5l9va','.eJxVjssKwjAQRX9FspbQxmmauNN9QRDXZSaZ2mpJoA834r-bYkFd3nMf3KeocZ7aeh55qDsv9iIX219G6O4cFsPfMFyjdDFMQ0dyicjVHWUVPffHNfs30OLYprYCAPa2cUbZzCsCKoBya7jcMRJCwsrlzpI2mrV3ZZFpxgYVswEwTRrlB4cpfl9-dBKnYWbCzflSVYfEh9j3iYrXG2kHR0o:1wGVis:jJduCkBfSrf9uZQCd5osLcV3Yej0EZw5kzYWep0zhbk','2026-05-09 05:38:34.675487'),('34kf7yyjl66cwmqk5i6yxv79c5wncz1h','.eJxVjs0KwjAQhF9FcpbQmE2beNN7QRDPZZNsbbUkkLZexHc3xYJ6nG9-mCdrcJ66Zh4pNb1neybY9pdZdHcKi-FvGK6Ruxim1Fu-RPjqjryOnobjmv0b6HDschuUKQS50gjprQcwuCtEiyS1VCQrwBa8dpIQkQjMTutSkSllUSkwHmwepQeFKX5ffnQWpzSTxc35UteHzFMchkzZ6w1AtUaz:1ulcqv:jp0g4cKBoVRal05QcS2WJEC-mbLn6OQ70d_Wp7589K0','2025-08-26 00:26:57.839332'),('ad39a1apgr3eyfjmg1f2efqkqxk54asj','.eJxVjs0KwjAQhF9FcpZi0ySbeNN7QRDPZbNJbbUkkLZexHc3xSJ6nG9-mCdrcJ66Zh59anrH9oyz7S-zSHcfFsPdMFxjQTFMqbfFEilWdyzq6PxwXLN_Ax2OXW6bUpMjMhYkAuhKE4CwkqNSFefoK0NCtVKQBgAjLe5apcloKbkprYA86h8-TPHzsvzqLE5p9hY350tdHzJPcRgyZa83GthGFg:1ujJfI:Ajg_u4fZ5r9_bMElRWdV2rSBYHDgDw7GxmUbdy9rOOI','2025-08-19 15:33:24.497333'),('adio47mo4gvw3lh5p3c8kf2tcembewqn','.eJxVjs0KwjAQhF9FcpbQmE2beNN7QRDPZZNsbbUkkLZexHc3xYJ6nG9-mCdrcJ66Zh4pNb1neybY9pdZdHcKi-FvGK6Ruxim1Fu-RPjqjryOnobjmv0b6HDschuUKQS50gjprQcwuCtEiyS1VCQrwBa8dpIQkQjMTutSkSllUSkwHmwepQeFKX5ffnQWpzSTxc35UteHzFMchkzZ6w1AtUaz:1uqdWm:vziNR8_NVZ-Vf6wyG6DJopLHisaw-ZtBRgT7Hiw3Ons','2025-09-08 20:10:52.400494'),('cgu2f1i2elkutcxdiplady59r5r7rj23','.eJxVjssKwjAQRX-ldC3Bpkkncaf7giCuy2Sa2mpIoK-N-O-mtYgu7-twn2mF09hW02D7qqvTQ8rT3a9nkB7WL0F9R38LjIIf-86wpcK2dGBlqK07bd0_QItDG9c6U1QTaQMSAVSuCEAYybEocs7R5ppE0UhBCgC0NLhvCkVaScl1ZgREqJ2tH8PnZfbVUZz7yRpMLteyPEa_D85Fdz0aXDLbtqPJhWGLVoB4vQG3rVDM:1tfww6:R4_TJbZO8VDbSGSamL3d0W3gslAtTNiyoMQnsZ2yXoE','2025-02-20 08:08:34.028894'),('coq9sw0rga34rnu1t5ww3xgxxsnyzv52','.eJxVjssKwjAQRX9FspbQxmmauNN9QRDXZSaZ2mpJoA834r-bYkFd3nMf3KeocZ7aeh55qDsv9iIX219G6O4cFsPfMFyjdDFMQ0dyicjVHWUVPffHNfs30OLYprYCAPa2cUbZzCsCKoBya7jcMRJCwsrlzpI2mrV3ZZFpxgYVswEwTRrlB4cpfl9-dBKnYWbCzflSVYfEh9j3iYrXG2kHR0o:1wE3rr:uKrOdyEEqH83ZXr83Dp7SGbcQu6t7VcO7RIs_nrFytM','2026-05-02 11:29:43.469926'),('nmzlfw0h4kh7g9wmqmag7v00k2k64u8f','.eJxVjs0KwjAQhF9FcpZi0ySbeNN7QRDPZbNJbbUkkLZexHc3xSJ6nG9-mCdrcJ66Zh59anrH9oyz7S-zSHcfFsPdMFxjQTFMqbfFEilWdyzq6PxwXLN_Ax2OXW6bUpMjMhYkAuhKE4CwkqNSFefoK0NCtVKQBgAjLe5apcloKbkprYA86h8-TPHzsvzqLE5p9hY350tdHzJPcRgyZa83GthGFg:1taZfl:_0e7QZN2WBnTYzZ1FhS0rBZZKAMRUf4HXMteoN8ImEw','2025-02-05 12:17:29.542126'),('sryq7eho5vyp9j71nenf9zxsvy1jix6b','.eJxVjssKwjAQRX9FspbQxmmauNN9QRDXZSaZ2mpJoA834r-bYkFd3nMf3KeocZ7aeh55qDsv9iIX219G6O4cFsPfMFyjdDFMQ0dyicjVHWUVPffHNfs30OLYprYCAPa2cUbZzCsCKoBya7jcMRJCwsrlzpI2mrV3ZZFpxgYVswEwTRrlB4cpfl9-dBKnYWbCzflSVYfEh9j3iYrXG2kHR0o:1vkhmT:S5Bbfe-61nlwZpa5gSf9yIlJtsGpzLSlrpWdAu5U_zM','2026-02-10 12:02:49.764511'),('y6s7zvyiau3210qllc07waha4oynidoa','.eJxVjssKwjAQRX9FspbQxmmauNN9QRDXZSaZ2mpJoA834r-bYkFd3nMf3KeocZ7aeh55qDsv9iIX219G6O4cFsPfMFyjdDFMQ0dyicjVHWUVPffHNfs30OLYprYCAPa2cUbZzCsCKoBya7jcMRJCwsrlzpI2mrV3ZZFpxgYVswEwTRrlB4cpfl9-dBKnYWbCzflSVYfEh9j3iYrXG2kHR0o:1wA1I7:I2ycdQqEP3NIoiLBD0nzo6YU8EgXBkvTnTYsFxdBUrE','2026-04-21 07:56:07.810852');
/*!40000 ALTER TABLE `django_session` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `tarjetas_destino`
--

DROP TABLE IF EXISTS `tarjetas_destino`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `tarjetas_destino` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `lugar` varchar(100) NOT NULL,
  `activo` tinyint(1) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=39 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `tarjetas_destino`
--

LOCK TABLES `tarjetas_destino` WRITE;
/*!40000 ALTER TABLE `tarjetas_destino` DISABLE KEYS */;
INSERT INTO `tarjetas_destino` VALUES (1,'Hospital Asociado Universitario Guadarrama',1),(2,'Hospital Central de la Cruz Roja San José y Santa Adela',1),(3,'Hospital Central de la Defensa \"Gómez Ulla\"',1),(4,'Hospital Clínico San Carlos',1),(5,'Hospital Dr. Rodriguez Lafora',1),(6,'Hospital El Escorial',1),(7,'Hospital de Emergencias Enfermera Isabel Zendal',1),(8,'Hospital Universitario Fundación Jiménez Díaz',1),(9,'Hospital General Universitario Gregorio Marañón',1),(10,'Hospital Universitario General de Villalba',1),(11,'Hospital Infantil Universitario Niño Jesús',1),(12,'Hospital La Fuenfría',1),(13,'Hospital Universitario 12 de Octubre',1),(14,'Hospital Universitario de Fuenlabrada',1),(15,'Hospital Universitario de Getafe',1),(16,'Hospital Universitario de La Princesa',1),(17,'Hospital Universitario de Móstoles',1),(18,'Hospital Universitario de Torrejón',1),(19,'Hospital Universitario del Henares',1),(20,'Hospital Universitario del Sureste',1),(21,'Hospital Universitario del Tajo',1),(22,'Hospital Universitario Fundación Alcorcón',1),(23,'Hospital Universitario Infanta Cristina',1),(24,'Hospital Universitario Infanta Elena',1),(25,'Hospital Universitario Infanta Leonor',1),(26,'Hospital Virgen de la Torre',1),(27,'Hospital Universitario Infanta Sofía',1),(28,'Hospital Universitario José Germain',1),(29,'Hospital Universitario La Paz',1),(30,'Hospital Carlos III',1),(31,'Hospital Cantoblanco',1),(32,'Hospital Universitario Príncipe de Asturias',1),(33,'Hospital Universitario Puerta de Hierro Majadahonda',1),(34,'Hospital Universitario Ramón y Cajal',1),(35,'Hospital Universitario Rey Juan Carlos',1),(36,'Hospital Universitario Santa Cristina',1),(37,'Hospital Universitario Severo Ochoa',1),(38,'Hospital Asociado Universitario Virgen de la Poveda',1);
/*!40000 ALTER TABLE `tarjetas_destino` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `tarjetas_evento`
--

DROP TABLE IF EXISTS `tarjetas_evento`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `tarjetas_evento` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `nombre` varchar(100) NOT NULL,
  `descripcion` varchar(200) DEFAULT NULL,
  `fecha` date DEFAULT NULL,
  `lugar` varchar(100) DEFAULT NULL,
  `latitud` double NOT NULL,
  `longitud` double NOT NULL,
  `codigo` varchar(10) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `tarjetas_evento`
--

LOCK TABLES `tarjetas_evento` WRITE;
/*!40000 ALTER TABLE `tarjetas_evento` DISABLE KEYS */;
INSERT INTO `tarjetas_evento` VALUES (1,'Prueba SUMMA','Prueba SUMMA','2025-01-22','Zendal',40.4839211,-3.6088767,'zendal');
/*!40000 ALTER TABLE `tarjetas_evento` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `tarjetas_historial`
--

DROP TABLE IF EXISTS `tarjetas_historial`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `tarjetas_historial` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `latitud` double DEFAULT NULL,
  `longitud` double DEFAULT NULL,
  `hora` datetime(6) NOT NULL,
  `observaciones` varchar(150) NOT NULL,
  `roll` bigint(20) NOT NULL,
  `tarjeta` bigint(20) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `tarjetas_historial_roll_1ad305e0_fk_tarjetas_roll_id` (`roll`),
  KEY `tarjetas_historial_tarjeta_eea0b3b1_fk_tarjetas_tarjeta_id` (`tarjeta`),
  CONSTRAINT `tarjetas_historial_roll_1ad305e0_fk_tarjetas_roll_id` FOREIGN KEY (`roll`) REFERENCES `tarjetas_roll` (`id`),
  CONSTRAINT `tarjetas_historial_tarjeta_eea0b3b1_fk_tarjetas_tarjeta_id` FOREIGN KEY (`tarjeta`) REFERENCES `tarjetas_tarjeta` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `tarjetas_historial`
--

LOCK TABLES `tarjetas_historial` WRITE;
/*!40000 ALTER TABLE `tarjetas_historial` DISABLE KEYS */;
/*!40000 ALTER TABLE `tarjetas_historial` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `tarjetas_patologia`
--

DROP TABLE IF EXISTS `tarjetas_patologia`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `tarjetas_patologia` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `tipo` varchar(100) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=3 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `tarjetas_patologia`
--

LOCK TABLES `tarjetas_patologia` WRITE;
/*!40000 ALTER TABLE `tarjetas_patologia` DISABLE KEYS */;
INSERT INTO `tarjetas_patologia` VALUES (1,'Traumatismo'),(2,'Cardiaca');
/*!40000 ALTER TABLE `tarjetas_patologia` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `tarjetas_psa`
--

DROP TABLE IF EXISTS `tarjetas_psa`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `tarjetas_psa` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `nombre` varchar(100) NOT NULL,
  `descripcion` varchar(200) DEFAULT NULL,
  `lugar` varchar(100) DEFAULT NULL,
  `latitud` double NOT NULL,
  `longitud` double NOT NULL,
  `codigo` varchar(10) NOT NULL,
  `activo` tinyint(1) NOT NULL,
  `evento` bigint(20) DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `tarjetas_psa_evento_83a28472_fk_tarjetas_evento_id` (`evento`),
  CONSTRAINT `tarjetas_psa_evento_83a28472_fk_tarjetas_evento_id` FOREIGN KEY (`evento`) REFERENCES `tarjetas_evento` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `tarjetas_psa`
--

LOCK TABLES `tarjetas_psa` WRITE;
/*!40000 ALTER TABLE `tarjetas_psa` DISABLE KEYS */;
INSERT INTO `tarjetas_psa` VALUES (1,'psa 1','PSA evento Zendal','Zendal',40.4839211,-3.6088767,'psaz1',1,1);
/*!40000 ALTER TABLE `tarjetas_psa` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `tarjetas_roll`
--

DROP TABLE IF EXISTS `tarjetas_roll`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `tarjetas_roll` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `nombre` varchar(100) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=5 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `tarjetas_roll`
--

LOCK TABLES `tarjetas_roll` WRITE;
/*!40000 ALTER TABLE `tarjetas_roll` DISABLE KEYS */;
INSERT INTO `tarjetas_roll` VALUES (1,'primer interviniente'),(2,'psa entrada'),(3,'psa salida'),(4,'control vehiculos');
/*!40000 ALTER TABLE `tarjetas_roll` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `tarjetas_tarjeta`
--

DROP TABLE IF EXISTS `tarjetas_tarjeta`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `tarjetas_tarjeta` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `num_t` varchar(100) NOT NULL,
  `edad` int(11) DEFAULT NULL,
  `sexo` varchar(32) NOT NULL,
  `filiacion` varchar(200) NOT NULL,
  `diagnostico` varchar(500) NOT NULL,
  `tratamiento` varchar(500) NOT NULL,
  `traslada_por` varchar(50) NOT NULL,
  `triaje_ini` varchar(10) NOT NULL,
  `triaje` varchar(10) NOT NULL,
  `estado_traslado` varchar(32) NOT NULL,
  `latitud` double DEFAULT NULL,
  `longitud` double DEFAULT NULL,
  `hora_ini` datetime(6) NOT NULL,
  `psa_in` datetime(6) DEFAULT NULL,
  `psa_out` datetime(6) DEFAULT NULL,
  `dest_in` datetime(6) DEFAULT NULL,
  `hora_fin` datetime(6) DEFAULT NULL,
  `pos_psa` varchar(100) NOT NULL,
  `imagen_file_front` varchar(100) DEFAULT NULL,
  `imagen_file_back` varchar(100) DEFAULT NULL,
  `evento` bigint(20) DEFAULT NULL,
  `patologia` bigint(20) DEFAULT NULL,
  `psa` bigint(20) DEFAULT NULL,
  `destino` bigint(20) DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `tarjetas_tarjeta_evento_76bd11aa_fk_tarjetas_evento_id` (`evento`),
  KEY `tarjetas_tarjeta_patologia_a562bfe5_fk_tarjetas_patologia_id` (`patologia`),
  KEY `tarjetas_tarjeta_psa_6268fb74_fk_tarjetas_psa_id` (`psa`),
  KEY `tarjetas_tarjeta_destino_50fcbca0_fk_tarjetas_destino_id` (`destino`),
  CONSTRAINT `tarjetas_tarjeta_destino_50fcbca0_fk_tarjetas_destino_id` FOREIGN KEY (`destino`) REFERENCES `tarjetas_destino` (`id`),
  CONSTRAINT `tarjetas_tarjeta_evento_76bd11aa_fk_tarjetas_evento_id` FOREIGN KEY (`evento`) REFERENCES `tarjetas_evento` (`id`),
  CONSTRAINT `tarjetas_tarjeta_patologia_a562bfe5_fk_tarjetas_patologia_id` FOREIGN KEY (`patologia`) REFERENCES `tarjetas_patologia` (`id`),
  CONSTRAINT `tarjetas_tarjeta_psa_6268fb74_fk_tarjetas_psa_id` FOREIGN KEY (`psa`) REFERENCES `tarjetas_psa` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=3 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `tarjetas_tarjeta`
--

LOCK TABLES `tarjetas_tarjeta` WRITE;
/*!40000 ALTER TABLE `tarjetas_tarjeta` DISABLE KEYS */;
INSERT INTO `tarjetas_tarjeta` VALUES (1,'1',30,'HOMBRE','','','','','AMARILLO','AMARILLO','PENDIENTE',40.4839211,-3.6098727,'2025-09-16 10:23:40.662253',NULL,NULL,NULL,NULL,'','','',1,NULL,NULL,NULL),(2,'2',11,'HOMBRE','','','','','ROJO','ROJO','GESTIONADO',40.4829211,-3.6098927,'2025-09-16 10:24:06.433147',NULL,NULL,NULL,NULL,'cama 1','','',1,1,1,1);
/*!40000 ALTER TABLE `tarjetas_tarjeta` ENABLE KEYS */;
UNLOCK TABLES;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2026-04-25  7:54:15
