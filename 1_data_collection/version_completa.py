"""
Freshdesk API Client - Exportar tickets a Excel
"""
import sys
import os
import csv

import requests
from dotenv import load_dotenv
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from requests.auth import HTTPBasicAuth

from pathlib import Path; sys.path.append(str(Path(__file__).parent.parent))

from settings import FRESHDESK_DOMAIN, FRESHDESK_API_KEY, CONTACTS_PATH, TICKETS_INFO_COMPLETA_PATH, FECHA_INICIO, FECHA_FIN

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

    def get_all_tickets(self, per_page: int = 100, fecha_inicio: str = None, fecha_fin: str = None) -> list:
        """
        Obtiene TODOS los tickets paginando automáticamente y filtrando por rango de fechas.

        Args:
            per_page: Tickets por página (máximo 100)
            fecha_inicio: Fecha de inicio en formato 'YYYY-MM-DD' (opcional)
            fecha_fin: Fecha de fin en formato 'YYYY-MM-DD' (opcional)

        Returns:
            Lista con todos los tickets
        """
        import time

        all_tickets = []
        page = 1

        print(f"Obteniendo todos los tickets...")

        # Preparar fecha para la API (formato ISO8601)
        api_updated_since = None
        if fecha_inicio:
            print(f"Filtrando por created_at >= {fecha_inicio}")
            api_updated_since = f"{fecha_inicio}T00:00:00Z"

        if fecha_fin:
            print(f"Filtrando por created_at <= {fecha_fin}")
        print()

        url = f"{self.base_url}/tickets"

        while True:
            print(f"Obteniendo página {page}...")
            params = {
                'page': page,
                'per_page': per_page,
                'include': 'stats,description'
            }

            # Inyectar updated_since para saltar el límite de 30 días
            if api_updated_since:
                params['updated_since'] = api_updated_since

            try:
                response = requests.get(
                    url,
                    auth=self.auth,
                    headers=self.headers,
                    params=params,
                    timeout=10
                )

                # Manejar rate limit
                if response.status_code == 429:
                    print("Rate limit alcanzado, esperando 60s...")
                    time.sleep(60)
                    continue

                # Verificar status code
                if response.status_code == 401:
                    print(f"Error 401: No autorizado. Verifica tu API Key.")
                    print(f"URL: {url}")
                    break
                elif response.status_code == 403:
                    print(f"Error 403: Acceso prohibido. Verifica los permisos de tu API Key.")
                    break
                elif response.status_code == 404:
                    print(f"Error 404: Dominio no encontrado. Verifica que el dominio sea correcto: {self.domain}")
                    break

                response.raise_for_status()
                data = response.json()

                # Los tickets vienen como un array directo
                if isinstance(data, list):
                    tickets_list = data
                else:
                    tickets_list = data.get('tickets', [])

                if not tickets_list or len(tickets_list) == 0:
                    print(f"Página {page}: Sin tickets encontrados (fin de resultados)")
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
                    else:
                        all_tickets.append(ticket)

                # Control de paginación: si devuelve menos tickets, es la última página
                if len(tickets_list) < per_page:
                    print(f"Página {page}: {len(tickets_list)} tickets. Fin de paginación.")
                    break

                print(f"Página {page}: {len(tickets_list)} tickets obtenidos")
                page += 1

            except requests.exceptions.RequestException as e:
                print(f"Error de conexión: {e}")
                break
            except Exception as e:
                print(f"Error inesperado: {e}")
                break

        print(f"\nTotal de tickets en rango: {len(all_tickets)}")
        return all_tickets

    def _create_descriptions_sheet(self, wb: Workbook):
        """
        Crea una hoja con las descripciones de todas las columnas

        Args:
            wb: Workbook de openpyxl
        """
        # Diccionario con descripciones en español
        descriptions = {
            "ID": "ID único del ticket",
            "Asunto": "Asunto del ticket",
            "Estado": "Estado del ticket (2: Abierto, 3: Pendiente, 4: Resuelto, 5: Cerrado)",
            "Prioridad": "Prioridad del ticket (1: Baja, 2: Media, 3: Alta, 4: Urgente)",
            "Email Solicitante": "Dirección de correo del solicitante",
            "Email Soporte": "Dirección de correo de soporte",
            "Emails CC": "Dirección de correo agregada en el campo 'CC' del email del ticket",
            "Emails Respuesta CC": "Dirección de correo agregada al responder al ticket",
            "Emails Reenviados": "Dirección(es) de correo agregada(s) al reenviar el ticket",
            "Etiquetas": "Etiquetas asociadas con el ticket",
            "Creado": "Fecha y hora de creación del ticket",
            "Resuelto": "Fecha y hora en que el ticket fue resuelto (resolved_at)",
            "Cerrado": "Fecha y hora en que el ticket fue cerrado (closed_at)",
            "Primera Respuesta Real": "Fecha y hora de la primera respuesta al ticket (first_responded_at)",
            "Vence": "Fecha que indica cuándo debe resolverse el ticket",
            "Primera Respuesta Vence": "Fecha que indica cuándo vence el tiempo para primera respuesta",
            "Consulta del usuario": "Contenido del ticket (descripción)",
            "Primera respuesta": "Contenido de la primera respuesta al ticket",
            "Respuestas posteriores": "Contenido de todas las respuestas después de la primera",
            "Total Respuestas adicionales": "Cantidad total de respuestas (excluyendo la solicitud inicial)",
            "Campos Personalizados": "Pares clave-valor para nombres y valores de campos personalizados",
            "Emails Ticket CC": "Dirección de correo agregada en el campo 'CC' del ticket"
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

    def export_to_excel(self, tickets: list, contacts_dict: dict = None, filename: str = "tickets.xlsx", excluded_domains: list = None):
        """
        Exporta los tickets a un archivo Excel con TODOS los atributos disponibles,
        filtrando por dominios excluidos.

        Args:
            tickets: Lista de tickets
            filename: Nombre del archivo de salida
            excluded_domains: Lista de dominios a excluir del Email Solicitante
        """
        try:
            # Si no se proporciona diccionario de contactos, inicializar vacío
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
                'noreply@tm.openai.com', 'chat-noreply@google.com'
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

            # Crear workbook y hoja
            wb = Workbook()
            ws = wb.active
            ws.title = "Tickets"

            # Definir mapeos de estado y prioridad
            status_map = {2: "Open", 3: "Pending", 4: "Resolved", 5: "Closed"}
            priority_map = {1: "Low", 2: "Medium", 3: "High", 4: "Urgent"}

            # Crear encabezados con TODOS los atributos
            headers = [
                "ID", "Asunto", "Estado", "Prioridad",
                "Email Solicitante", "Email Soporte",
                "Emails CC", "Emails Respuesta CC", "Emails Reenviados",
                "Etiquetas",
                "Creado", "Resuelto", "Cerrado", "Primera Respuesta Real",
                "Vence", "Primera Respuesta Vence",
                "Consulta del usuario",
                "Primera respuesta", "Respuestas posteriores", "Total Respuestas adicionales", "Campos Personalizados", "Emails Ticket CC"
            ]
            ws.append(headers)

            # Estilo para encabezados
            header_font = Font(bold=True, color="FFFFFF")
            header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
            header_alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

            for cell in ws[1]:
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = header_alignment

            # Agregar datos de tickets con TODOS los atributos
            total_tickets = len(tickets)
            tickets_excluidos = 0
            print(f"\nExportando {total_tickets} tickets a Excel...")

            for idx, ticket in enumerate(tickets, 1):
                # Mostrar progreso cada 10 tickets o en el último
                if idx % 10 == 0 or idx == total_tickets:
                    print(f"  Procesando ticket {idx}/{total_tickets} ({(idx/total_tickets)*100:.1f}%)", end='\r')

                # Emails - obtener primero para filtrar
                requester_id = ticket.get('requester_id', 'N/A')

                # Obtener email del solicitante desde el diccionario de contactos
                requester_email = ticket.get('email', 'N/A')
                if requester_email == 'N/A' and requester_id != 'N/A' and requester_id in contacts_dict:
                    requester_email = contacts_dict[requester_id]

                # ==============================================================================
                # FILTROS DE EXCLUSIÓN
                # ==============================================================================

                # A) Si el correo es "N/A" -> Saltar
                if requester_email == 'N/A':
                    tickets_excluidos += 1
                    continue

                # B) Verificar si el correo contiene algún dominio prohibido
                if self._is_email_excluded(requester_email, excluded_domains):
                    tickets_excluidos += 1
                    continue

                # ==============================================================================

                # Atributos básicos
                ticket_id = ticket.get('id', '')
                subject = ticket.get('subject', '')
                status = status_map.get(ticket.get('status'), 'Desconocido')
                priority = priority_map.get(ticket.get('priority'), 'Desconocido')

                support_email = ticket.get('support_email', 'N/A')

                # Emails CC y reenviados
                cc_emails = ', '.join(ticket.get('cc_emails', [])) or 'N/A'
                reply_cc_emails = ', '.join(ticket.get('reply_cc_emails', [])) or 'N/A'
                fwd_emails = ', '.join(ticket.get('fwd_emails', [])) or 'N/A'

                # Etiquetas
                tags = ticket.get('tags', [])
                tags_str = ', '.join(tags) if tags else 'Sin etiquetas'

                # Fechas
                created_at = ticket.get('created_at', '')[:19].replace('T', ' ') if ticket.get('created_at') else 'N/A'
                due_by = ticket.get('due_by', '')[:10] if ticket.get('due_by') else 'N/A'
                fr_due_by = ticket.get('fr_due_by', '')[:10] if ticket.get('fr_due_by') else 'N/A'

                # Fechas de stats (resolved_at, closed_at, first_responded_at)
                stats = ticket.get('stats', {}) or {}
                resolved_at = stats.get('resolved_at', '')[:19].replace('T', ' ') if stats.get('resolved_at') else 'N/A'
                closed_at = stats.get('closed_at', '')[:19].replace('T', ' ') if stats.get('closed_at') else 'N/A'
                first_responded_at = stats.get('first_responded_at', '')[:19].replace('T', ' ') if stats.get('first_responded_at') else 'N/A'

                # Descripción
                description = ticket.get('description_text') or ticket.get('description', '')

                # Conversaciones (separadas en consulta inicial y respuestas)
                consulta_inicial, respuestas = self.get_ticket_conversations(ticket_id)

                # Total de respuestas
                total_respuestas = self.count_ticket_responses(ticket_id)

                # Campos personalizados
                custom_fields = ticket.get('custom_fields', {})
                custom_fields_str = str(custom_fields) if custom_fields else 'N/A'

                # Emails adicionales
                ticket_cc_emails = ', '.join(ticket.get('ticket_cc_emails', [])) or 'N/A'

                ws.append([
                    ticket_id, subject, status, priority,
                    requester_email, support_email,
                    cc_emails, reply_cc_emails, fwd_emails,
                    tags_str,
                    created_at, resolved_at, closed_at, first_responded_at,
                    due_by, fr_due_by,
                    description,
                    consulta_inicial, respuestas, total_respuestas, custom_fields_str, ticket_cc_emails
                ])

            print(f"\n  Tickets procesados: {total_tickets}/{total_tickets} (100%)")

            # Ajustar ancho de columnas automáticamente
            for col_num in range(1, len(headers) + 1):
                ws.column_dimensions[get_column_letter(col_num)].width = 18

            # Alinear contenido
            for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
                for cell in row:
                    cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)

            # Crear hoja de descripciones
            self._create_descriptions_sheet(wb)

            # Guardar archivo
            wb.save(filename)

            tickets_incluidos = total_tickets - tickets_excluidos
            print(f"\nTickets exportados a {filename}")
            print(f"  Total procesados: {total_tickets}")
            print(f"  Excluidos (dominios bloqueados o N/A): {tickets_excluidos}")
            print(f"  Incluidos en Excel: {tickets_incluidos}")
            print("  Hoja 'Descripcion de Columnas' incluida automaticamente")
            return filename

        except Exception as e:
            print(f"Error al exportar tickets a Excel: {e}")
            return None


def main(fecha_inicio: str = None, fecha_fin: str = None):
    """
    Ejecuta el flujo completo de obtención de tickets

    Args:
        fecha_inicio: Fecha de inicio en formato 'YYYY-MM-DD' (opcional).
                     Obtiene tickets actualizados desde esta fecha
        fecha_fin: Fecha de fin en formato 'YYYY-MM-DD' (opcional).
                  Usada para iterar por rango de fechas
    """

    # Configuración desde settings
    CONTACTS_CSV_PATH = CONTACTS_PATH
    TICKETS_XLSX_PATH = TICKETS_INFO_COMPLETA_PATH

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

    # 3. Exportar a Excel
    client.export_to_excel(
        tickets,
        contacts_dict=contacts_dict,
        filename=TICKETS_XLSX_PATH
    )
    print("¡Listo! El archivo se creó correctamente.")


if __name__ == "__main__":
    # Configuración de fechas desde settings
    fecha_inicio = FECHA_INICIO
    fecha_fin = FECHA_FIN

    print(f"Configuración de fechas:")
    print(f"   Inicio: {fecha_inicio}")
    print(f"   Fin: {fecha_fin or 'Sin límite'}")

    main(fecha_inicio=fecha_inicio, fecha_fin=fecha_fin)
