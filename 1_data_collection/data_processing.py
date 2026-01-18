"""
Freshdesk API Client - Exportar tickets a Excel
"""
import sys

import requests
import os
import csv
from dotenv import load_dotenv
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from requests.auth import HTTPBasicAuth

from pathlib import Path; sys.path.append(str(Path(__file__).parent.parent))

from settings import FRESHDESK_DOMAIN, FRESHDESK_API_KEY, CONTACTS_PATH, TICKETS_CLEAN_PATH, FECHA_INICIO, FECHA_FIN

# Cargar variables de entorno desde .env
load_dotenv()



class FreshdeskAPIClient:
    """Cliente para consultar tickets de Freshdesk"""

    def __init__(self, domain: str, api_key: str):
        """
        Inicializa el cliente de Freshdesk

        Args:
            domain: Dominio de Freshdesk (ej: "company.freshdesk.com")
            api_key: API Key de Freshdesk
        """
        self.domain = domain
        self.api_key = api_key
        self.base_url = f"https://{domain}/api/v2"
        self.auth = HTTPBasicAuth(api_key, 'x')
        self.headers = {"Content-Type": "application/json"}

    def _clean_text(self, text: str) -> str:
        """
        Limpia el texto eliminando:
        1. Encabezados de reenvío (Forwarded message).
        2. Pies de página legales (Aviso Legal, Confidentiality Notice).
        3. Markdown, URLs y Emojis.
        """
        import re

        if not text or not isinstance(text, str):
            return ""

        # ==============================================================================
        # 1. ELIMINAR ENCABEZADOS DE REENVÍO (NUEVO)
        # ==============================================================================
        # Detecta "---------- Forwarded message ---------" y borra hasta el final de los headers
        text = re.sub(r'---------- Forwarded message ---------[\s\S]*?(Subject:|Asunto:).*?\n.*?\n', '', text, flags=re.IGNORECASE)
        
        # Detecta encabezados estilo Outlook: "De: ... Enviado el: ... Para: ..."
        text = re.sub(r'De:.*?\nEnviado.*?:.*?\nPara:.*?\nAsunto:.*?\n', '', text, flags=re.IGNORECASE)

        # ==============================================================================
        # 2. ELIMINAR PIE DE PÁGINA LEGAL / DISCLAIMER (NUEVO)
        # ==============================================================================
        # Caso A: La línea de dos puntos larga ":::::::::::::::::::::::::::::" y todo lo que sigue
        text = re.sub(r':{10,}[\s\S]*', '', text)

        # Caso B: La frase "AVISO LEGAL:" y todo lo que sigue hasta el final del texto
        text = re.sub(r'AVISO LEGAL:[\s\S]*', '', text, flags=re.IGNORECASE)
        
        # Caso C: La frase "Este mensaje y/o sus anexos son confidenciales" (común en Univalle) y todo lo que sigue
        text = re.sub(r'Este mensaje y/o sus anexos son confidenciales[\s\S]*', '', text, flags=re.IGNORECASE)

        # ==============================================================================
        # 3. LIMPIEZA DE FORMATO (MARKDOWN, EMOJIS, ETC.)
        # ==============================================================================
        
        # Eliminar imágenes Markdown ![texto](url)
        text = re.sub(r'!\[.*?\]\(.*?\)', '', text)

        # Eliminar URLs Markdown pero dejar el texto: [Google](http://google.com) -> Google
        text = re.sub(r'\[([^\]]+)\]\(.*?\)', r'\1', text)

        # Eliminar URLs crudas
        text = re.sub(r'http[s]?://\S+', '', text)
        text = re.sub(r'www\.\S+', '', text)

        # Eliminar etiquetas HTML
        text = re.sub(r'<[^>]+>', ' ', text)

        # Eliminar Emojis y caracteres raros (Deja letras, números, tildes y puntuación)
        text = re.sub(r'[^\w\s,.:;?!@#%\-áéíóúÁÉÍÓÚñÑüÜ]', '', text)

        # Colapsar espacios múltiples y líneas vacías extra
        text = re.sub(r'\s+', ' ', text).strip()

        return text

    def _is_email_excluded(self, email: str, excluded_domains: list = None) -> bool:
        """
        Verifica si un email pertenece a un dominio excluido

        Args:
            email: Dirección de correo a verificar
            excluded_domains: Lista de dominios a excluir (ej: ['freshdesk.com', 'sentry.com'])

        Returns:
            True si el email debe ser excluido, False en caso contrario
        """
        if not excluded_domains or email == 'N/A':
            return False

        email_lower = email.lower()
        for domain in excluded_domains:
            domain_lower = domain.lower()
            if domain_lower in email_lower:
                return True
        return False

    def count_ticket_responses(self, ticket_id: int) -> int:
        """
        Cuenta el total de respuestas en un ticket (incluyendo primera respuesta y posteriores)

        Args:
            ticket_id: ID del ticket

        Returns:
            Número total de respuestas (excluyendo solo la consulta inicial del usuario)
        """
        try:
            url = f"{self.base_url}/tickets/{ticket_id}/conversations"
            response = requests.get(
                url,
                auth=self.auth,
                headers=self.headers,
                timeout=10
            )
            response.raise_for_status()
            data = response.json()

            # Los datos pueden venir como array directo o en una llave
            if isinstance(data, list):
                conversations_list = data
            else:
                conversations_list = data.get('conversations', [])

            # Total de respuestas = total de conversaciones - 1 (la consulta inicial del usuario)
            # Esto incluye: Primera respuesta + Respuestas posteriores
            if len(conversations_list) <= 1:
                return 0

            return len(conversations_list) - 1

        except:
            return 0

    def get_ticket_conversations(self, ticket_id: int) -> tuple:
        """
        Obtiene todas las conversaciones de un ticket y retorna la consulta inicial y las respuestas por separado

        Args:
            ticket_id: ID del ticket

        Returns:
            Tupla (consulta_inicial, respuestas_concatenadas)
        """
        try:
            url = f"{self.base_url}/tickets/{ticket_id}/conversations"
            response = requests.get(
                url,
                auth=self.auth,
                headers=self.headers,
                timeout=10
            )
            response.raise_for_status()
            data = response.json()

            # Los datos pueden venir como array directo o en una llave
            if isinstance(data, list):
                conversations_list = data
            else:
                conversations_list = data.get('conversations', [])

            if not conversations_list:
                return 'N/A', 'N/A'

            # La primera conversación es la consulta inicial
            consulta_inicial = conversations_list[0].get('body_text', 'N/A')

            # Las demás son las respuestas
            respuestas = []
            for conversation in conversations_list[1:]:
                body_text = conversation.get('body_text', '')
                if body_text:
                    respuestas.append(body_text)

            respuestas_text = '\n---\n'.join(respuestas) if respuestas else 'N/A'

            return consulta_inicial, respuestas_text

        except Exception as e:
            return 'N/A', 'N/A'

    def _save_contacts_to_csv(self, contacts_dict: dict, filename):
        """
        Guarda el diccionario de contactos en un archivo CSV

        Args:
            contacts_dict: Diccionario {requester_id: email}
            filename: Ruta del archivo CSV
        """
        try:
            # Crear directorio si no existe
            directory = os.path.dirname(filename)
            if directory and not os.path.exists(directory):
                os.makedirs(directory)

            with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.writer(csvfile)
                writer.writerow(['requester_id', 'email'])
                for requester_id, email in contacts_dict.items():
                    writer.writerow([requester_id, email])

            print(f"Contactos guardados en {filename}")
        except Exception as e:
            print(f"Error al guardar contactos: {e}")

    def _load_contacts_from_csv(self, filename: str) -> dict:
        """
        Carga los contactos desde un archivo CSV

        Args:
            filename: Ruta del archivo CSV

        Returns:
            Diccionario {requester_id: email}
        """
        contacts_dict = {}
        try:
            if not os.path.exists(filename):
                return contacts_dict

            with open(filename, 'r', encoding='utf-8') as csvfile:
                reader = csv.DictReader(csvfile)
                for row in reader:
                    requester_id = row['requester_id']
                    email = row['email']
                    contacts_dict[int(requester_id)] = email

            print(f"Contactos cargados desde {filename} ({len(contacts_dict)} registros)")
            return contacts_dict
        except Exception as e:
            print(f"Error al cargar contactos: {e}")
            return contacts_dict

    def get_all_contacts(self, per_page: int = 100) -> dict:
        """
        Obtiene TODOS los contactos y devuelve un diccionario con requester_id como clave

        Args:
            per_page: Contactos por página (máximo 100)

        Returns:
            Diccionario {requester_id: email}
        """
        contacts_dict = {}
        page = 1

        while True:
            print(f"Obteniendo contactos página {page}...")
            url = f"{self.base_url}/contacts"
            params = {
                'page': page,
                'per_page': per_page
            }

            try:
                response = requests.get(
                    url,
                    auth=self.auth,
                    headers=self.headers,
                    params=params,
                    timeout=10
                )
                response.raise_for_status()
                data = response.json()

                # Los contactos vienen como un array directo
                if isinstance(data, list):
                    contacts_list = data
                else:
                    contacts_list = data.get('contacts', [])

                if not contacts_list or len(contacts_list) == 0:
                    break

                # Agregar contactos al diccionario
                for contact in contacts_list:
                    contact_id = contact.get('id')
                    email = contact.get('email', 'N/A')
                    if contact_id:
                        contacts_dict[contact_id] = email

                print(f"Página {page}: {len(contacts_list)} contactos obtenidos")
                page += 1

            except Exception as e:
                print(f"Error obteniendo contactos: {e}")
                break

        print(f"Total de contactos cargados: {len(contacts_dict)}")
        return contacts_dict

    def get_all_tickets(self, fecha_inicio: str = None, fecha_fin: str = None) -> list:
        """
        Obtiene tickets desde una fecha inicial usando updated_since para saltar el limite de 30 dias.
        """
        import time
        from datetime import datetime

        all_tickets = []
        page = 1
        per_page = 100

        print(f"Obteniendo todos los tickets...")

        # ### CAMBIO IMPORTANTE 1: Preparar fecha para la API
        # La API requiere formato ISO8601 (YYYY-MM-DDTHH:MM:SSZ)
        api_updated_since = None
        if fecha_inicio:
            print(f"Filtrando por created_at >= {fecha_inicio}")
            # Asumimos que si quieres tickets CREADOS desde X fecha,
            # traemos tickets ACTUALIZADOS desde esa fecha (para que la API no corte a 30 días)
            api_updated_since = f"{fecha_inicio}T00:00:00Z"

        if fecha_fin:
            print(f"Filtrando por created_at <= {fecha_fin}")
        print()

        try:
            url = f"{self.base_url}/tickets"

            while True:
                params = {
                    'page': page,
                    'per_page': per_page,
                    'include': 'description'
                }

                # ### CAMBIO IMPORTANTE 2: Inyectar el parámetro en la petición
                # Si no ponemos esto, Freshdesk solo devuelve los últimos 30 días
                if api_updated_since:
                    params['updated_since'] = api_updated_since

                response = requests.get(
                    url,
                    auth=self.auth,
                    headers=self.headers,
                    params=params,
                    timeout=10
                )

                # Manejar errores
                if response.status_code == 429:
                    print("⚠️ Rate limit alcanzado, esperando 60s...")
                    time.sleep(60)
                    continue
                elif response.status_code != 200:
                    print(f"Error {response.status_code}: {response.text}")
                    break

                data = response.json()

                if isinstance(data, list):
                    tickets_list = data
                else:
                    tickets_list = data.get('tickets', [])

                if not tickets_list:
                    break

                # Filtrar por fecha de creación en memoria
                for ticket in tickets_list:
                    created_at = ticket.get('created_at', '')
                    if created_at:
                        fecha_creacion = created_at.split('T')[0]

                        # Verificar si está dentro del rango
                        if fecha_inicio and fecha_creacion < fecha_inicio:
                            continue
                        if fecha_fin and fecha_creacion > fecha_fin:
                            continue

                        all_tickets.append(ticket)

                # ### CAMBIO IMPORTANTE 3: Control de paginación
                # Si la API devuelve menos tickets de los pedidos, es la última página
                if len(tickets_list) < per_page:
                    print(f"Página {page}: {len(tickets_list)} tickets. Fin de paginación.")
                    break

                print(f"Página {page}: {len(tickets_list)} tickets obtenidos...")
                page += 1

            print(f"\nTotal de tickets en rango: {len(all_tickets)}")

        except Exception as e:
            print(f"Error: {e}")

        return all_tickets

    def _create_descriptions_sheet(self, wb: Workbook):
        """
        Crea una hoja con las descripciones de todas las columnas

        Args:
            wb: Workbook de openpyxl
        """
        # Diccionario con descripciones en español
        descriptions = {
            "Asunto": "Asunto del ticket",
            "Email Solicitante": "Dirección de correo del solicitante",
            "Consulta del usuario": "Contenido HTML del ticket (descripción)",
            "Etiquetas": "Etiquetas asociadas con el ticket"
        }

        # Crear nueva hoja al inicio
        ws_desc = wb.create_sheet("Descripción de Columnas", 0)

        # Encabezados
        ws_desc.append(["Columna", "Descripción"])

        # Estilos para encabezados
        header_font = Font(bold=True, color="FFFFFF", size=12)
        header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
        header_alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

        for cell in ws_desc[1]:
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment

        # Agregar filas con descripciones
        for column_name, description in descriptions.items():
            ws_desc.append([column_name, description])

        # Aplicar estilos a las celdas de datos
        border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )

        for row in ws_desc.iter_rows(min_row=2, max_row=ws_desc.max_row):
            for cell in row:
                cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
                cell.border = border

        # Ajustar ancho de columnas
        ws_desc.column_dimensions['A'].width = 30
        ws_desc.column_dimensions['B'].width = 80

        # Congelar la primera fila
        ws_desc.freeze_panes = 'A2'

    def export_to_excel(self, tickets: list, contacts_dict: dict, filename: str, excluded_domains: list = []):
        """
        Exporta los tickets a un archivo Excel filtrando por dominios excluidos, N/A y limpiando texto.
        """
        try:
            if contacts_dict is None:
                contacts_dict = {}

            # ==============================================================================
            # LISTA MAESTRA DE BLOQUEO (Agrega aquí nuevos dominios en el futuro)
            # ==============================================================================
            default_exclusions = [
                'freshdesk', 'sentry', 'rollbar', 'mail.rollbar', 'mailjet',  # Técnicos
                'danalyticspro.co',                                           # Interno
                'anthropic', 'claude',                                        # IA / Bots
                'communication.microsoft', 'github', 'freshworks',            # Notificaciones

                 # Spam / Personales
                'cursowebinario', 'email.vidiq', 'icloud', 'no-reply@accounts.google.com', 
                'noreply@tm.openai.com', 'noreply@tm.openai.com', 'chat-noreply@google.com'      
            ]

            # Si el usuario pasa una lista vacía o None, usamos la por defecto.
            # Si pasa una lista, la combinamos con la nuestra para no perder reglas.
            if not excluded_domains:
                excluded_domains = default_exclusions
            else:
                excluded_domains = list(set(excluded_domains + default_exclusions))

            # Crear directorio si no existe
            directory = os.path.dirname(filename)
            if directory and not os.path.exists(directory):
                os.makedirs(directory)

            wb = Workbook()
            ws = wb.active
            ws.title = "Tickets"

            # Encabezados
            headers = ["Asunto", "Email Solicitante", "Consulta del usuario", "Etiquetas"]
            ws.append(headers)

            # Estilo para encabezados
            header_font = Font(bold=True, color="FFFFFF")
            header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
            header_alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

            for cell in ws[1]:
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = header_alignment

            tickets_excluidos = 0
            
            # --- PROCESAMIENTO DE TICKETS ---
            for ticket in tickets:
                subject = ticket.get('subject', '')

                # Obtener email
                requester_id = ticket.get('requester_id', 'N/A')
                requester_email = ticket.get('email', 'N/A')
                
                # Intentar recuperar email desde el diccionario de contactos si falta
                if requester_email == 'N/A' and requester_id != 'N/A' and requester_id in contacts_dict:
                    requester_email = contacts_dict[requester_id]

                # ==============================================================================
                # 1. FILTROS DE EXCLUSIÓN (Actualizado con tu lista nueva)
                # ==============================================================================
                
                # A) Si el correo es "N/A" -> Saltar
                if requester_email == 'N/A':
                    tickets_excluidos += 1
                    continue

                # B) Verificar si el correo contiene alguna palabra prohibida
                # (Usa la función _is_email_excluded que ya tienes en tu clase)
                if self._is_email_excluded(requester_email, excluded_domains):
                    tickets_excluidos += 1
                    continue

                # ==============================================================================
                # 2. LIMPIEZA DE DESCRIPCIÓN
                # ==============================================================================
                description = ticket.get('description_text') or ticket.get('description', '')
                
                # Aplicamos la limpieza de texto (Markdown, Emojis, AVISO LEGAL, etc.)
                description = self._clean_text(description)

                # ==============================================================================

                # Procesar etiquetas
                tags = ticket.get('tags', [])
                filtered_tags = []
                for tag in tags:
                    tag_lower = tag.lower().strip()
                    if 'unal' in tag_lower or 'univalle' in tag_lower or 'externado' in tag_lower or 'rollbar' in tag_lower:
                        continue
                    if 'dexia' in tag_lower or 'éxito académico' in tag_lower or 'éxito academico' in tag_lower or 'exito académico' in tag_lower or 'exito acadéeico' in tag_lower:
                        filtered_tags.append('Academic Success')
                    elif 'curiculo' in tag_lower or 'curriculo' in tag_lower or 'currículo' in tag_lower:
                        filtered_tags.append('Curriculo')
                    else:
                        filtered_tags.append(tag)

                # Remover duplicados
                seen = set()
                unique_tags = []
                for tag in filtered_tags:
                    if tag not in seen:
                        unique_tags.append(tag)
                        seen.add(tag)

                tags_str = ', '.join(unique_tags) if unique_tags else 'Sin etiquetas'

                # Agregar fila al Excel
                ws.append([subject, requester_email, description, tags_str])

            # Ajustar ancho de columnas
            for col_num in range(1, len(headers) + 1):
                ws.column_dimensions[get_column_letter(col_num)].width = 25

            # Alinear celdas
            for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
                for cell in row:
                    cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)

            wb.save(filename)
            
            tickets_incluidos = len(tickets) - tickets_excluidos
            print(f"Tickets exportados a {filename}")
            print(f"  Total procesado: {len(tickets)}")
            print(f"  Excluidos: {tickets_excluidos}")
            print(f"  Incluidos en Excel: {tickets_incluidos}")
            return filename

        except Exception as e:
            print(f"Error al exportar tickets a Excel: {e}")
            return None

def main(fecha_inicio: str = None, fecha_fin: str = None, excluded_domains: list = None):
    """
    Ejecuta el flujo completo de obtención y limpieza de tickets

    Args:
        fecha_inicio: Fecha de inicio en formato 'YYYY-MM-DD' (opcional).
                     Obtiene tickets actualizados desde esta fecha
        fecha_fin: Fecha de fin en formato 'YYYY-MM-DD' (opcional).
                  Usada para iterar por rango de fechas
        excluded_domains: Lista de dominios a excluir del Email Solicitante.
                         Por defecto: ['freshdesk.com', 'sentry.com', 'mail.rollbar.com']
    """

    # Configuración desde settings
    CONTACTS_CSV_PATH = CONTACTS_PATH
    TICKETS_XLSX_PATH = TICKETS_CLEAN_PATH

    print("=== GENERANDO REPORTE DE TICKETS FRESHDESK ===\n")

    client = FreshdeskAPIClient(domain=FRESHDESK_DOMAIN, api_key=FRESHDESK_API_KEY)

    # 1. Cargar contactos desde CSV o descargar si no existe
    print("Verificando contactos...")

    # Intentar cargar desde CSV
    contacts_dict = client._load_contacts_from_csv(CONTACTS_CSV_PATH)

    # Si no existe el CSV, descargar desde API
    if not contacts_dict:
        print("Descargando contactos desde Freshdesk API...")
        contacts_dict = client.get_all_contacts()
        # Guardar para futuras ejecuciones
        client._save_contacts_to_csv(contacts_dict, CONTACTS_CSV_PATH)
    print()

    # 2. Obtener tickets (con filtro por fecha de creación si se especifica)
    if fecha_inicio or fecha_fin:
        print(f"\nObteniendo tickets y filtrando por fecha de creación...")
        if fecha_inicio:
            print(f"  Desde: {fecha_inicio}")
        if fecha_fin:
            print(f"  Hasta: {fecha_fin}")
        print()

    tickets = client.get_all_tickets(fecha_inicio=fecha_inicio, fecha_fin=fecha_fin)
    print(f"\nTotal de tickets obtenidos (en rango): {len(tickets)}\n")

    # 3. Exportar a Excel con filtros
    if excluded_domains is None:
        excluded_domains = ['freshdesk', 'sentry', 'mail.rollbar', 'rollbar']

    client.export_to_excel(
        tickets,
        contacts_dict=contacts_dict,
        filename=TICKETS_XLSX_PATH,
        excluded_domains=excluded_domains
    )
    print("¡Listo! El archivo se creó en la carpeta ml_predicciones.")


if __name__ == "__main__":
    # Configuración de fechas desde settings
    fecha_inicio = FECHA_INICIO
    fecha_fin = FECHA_FIN
    
    print(f"📅 Configuración de fechas:")
    print(f"   Inicio: {fecha_inicio}")
    print(f"   Fin: {fecha_fin or 'Sin límite'}")
    
    main(fecha_inicio=fecha_inicio, fecha_fin=fecha_fin)
