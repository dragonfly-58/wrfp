import tkinter as tk
from tkinter import ttk, messagebox
import mysql.connector
from mysql.connector import Error
from datetime import datetime, timedelta
from tkcalendar import DateEntry
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, landscape
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_CENTER
from reportlab.pdfgen import canvas
from collections import defaultdict
import os

# Import your custom styles 
from app_styles import (
    get_report_styles, 
    COLORS, 
    TABLE_HEADER_STYLE,
    TABLE_DATA_STYLE,
    TABLE_TOTAL_STYLE,
    format_datetime_now,
    parse_week_code,
    get_company_header,
    format_date
)
# forms 
from forms import (
    AddLoggerForm, 
    EditLoggerForm, 
    AddContractorForm, 
    AddScaleSlipForm,
    ViewSlipRecordsWindow,
    ViewLoggersWindow,
    ReportsDashboardWindow,
    EnterContractInfoForm,
    ViewPaidOutWindow,
    AddPaidOutForm,
    EditPaidOutForm,
    SearchExportSlipsForm,
    EditScaleSlipForm    
)

# ========== CONSTANTS ==========
SLIP_NUMBER_LENGTH = 5
CONTRACT_NONE_OPTION = "-- None --"

# ========== DATABASE CONFIGURATION ==========
# TODO: Move credentials to environment variables or secure config file
DB_CONFIG = {
    'host': 'localhost',
    'user': 'dbadmin',
    'password': 'Create63!!',  # ⚠️ Move to environment variable
    'database': 'logger'
}


# ========== DATABASE FUNCTIONS ==========
def get_connection():
    """Create and return a MySQL database connection."""
    try:
        return mysql.connector.connect(**DB_CONFIG)
    except Error as e:
        messagebox.showerror("Connection Error", f"Failed to connect to database:\n{str(e)}")
        return None


def execute_query(query, params=None, fetch=True):
    """
    Execute a database query with error handling.
    
    Args:
        query: SQL query string
        params: Query parameters (tuple)
        fetch: Whether to fetch results (default True)
    
    Returns:
        For SELECT: (headers, data) tuple
        For INSERT/UPDATE/DELETE: affected row count
        On error: ([], []) for SELECT or None for others
    """
    try:
        conn = get_connection()
        if not conn:
            return ([], []) if fetch else None
        
        cursor = conn.cursor()
        cursor.execute(query, params or ())
        
        if fetch:
            data = cursor.fetchall()
            headers = [i[0] for i in cursor.description] if cursor.description else []
            cursor.close()
            conn.close()
            return headers, data
        else:
            conn.commit()
            affected = cursor.rowcount
            cursor.close()
            conn.close()
            return affected
            
    except Error as e:
        print(f"Database Error: {e}")
        messagebox.showerror("Database Error", str(e))
        return ([], []) if fetch else None


def load_dropdown_data(table, column, where_clause=""):
    """
    Generic function to load distinct dropdown values from database.
    
    Args:
        table: Table name
        column: Column name
        where_clause: Optional WHERE clause
    
    Returns:
        List of values
    """
    query = f"""
        SELECT DISTINCT {column} 
        FROM {table} 
        WHERE {column} IS NOT NULL AND {column} != ''
        {where_clause}
        ORDER BY {column}
    """
    _, data = execute_query(query)
    return [row[0] for row in data]


def load_loggers():
    """Load logger IDs and names."""
    headers, data = execute_query("SELECT Logger_ID, LoggerName FROM loggers ORDER BY LoggerName")
    logger_ids = [r[0] for r in data]
    logger_names = [r[1] for r in data]
    return logger_ids, logger_names


def load_contracts():
    """Load contract IDs and types."""
    headers, data = execute_query("SELECT Contract_ID, Contract FROM contract_type")
    contract_ids = [None] + [r[0] for r in data]
    contract_types = [CONTRACT_NONE_OPTION] + [r[1] for r in data]
    return contract_ids, contract_types

# Simplified dropdown loaders
def load_species():
    return load_dropdown_data('log_entry', 'Species')

def load_logtypes():
    return load_dropdown_data('log_entry', 'Type')

def load_length():
    return load_dropdown_data('log_entry', 'Length')

def load_size():
    return load_dropdown_data('log_entry', 'Size')

def load_weeks():
    return load_dropdown_data('log_entry', 'Week_Code')


# ========== UTILITY FUNCTIONS ==========
def get_week_code(date_input):
    """
    Calculate week number + last 2 digits of year (Thursday start).
    
    Args:
        date_input: String, datetime, or date object
    
    Returns:
        Week code string (e.g., "4324") or empty string on error
    """
    try:
        # Convert input to datetime
        if isinstance(date_input, str):
            for fmt in ["%Y-%m-%d", "%m/%d/%Y", "%m-%d-%Y", "%Y/%m/%d"]:
                try:
                    date_obj = datetime.strptime(date_input, fmt)
                    break
                except ValueError:
                    continue
            else:
                return ""
        elif isinstance(date_input, datetime):
            date_obj = date_input
        else:
            date_obj = datetime(date_input.year, date_input.month, date_input.day)
        
        # Calculate Thursday of the week
        days_since_thursday = (date_obj.weekday() - 3) % 7
        thursday = date_obj - timedelta(days=days_since_thursday)
        
        # Calculate week number
        jan_1 = datetime(thursday.year, 1, 1)
        first_thursday = jan_1 + timedelta(days=(3 - jan_1.weekday()) % 7)
        week_num = ((thursday - first_thursday).days // 7) + 1
        year_short = thursday.year % 100
        
        return f"{week_num}{year_short:02d}"
    except Exception as e:
        print(f"Error calculating week code: {e}")
        return ""


def validate_slip_number(slip_num):
    """
    Validate scale slip number format.
    
    Returns:
        (is_valid, error_message) tuple
    """
    if not slip_num:
        return False, "Scale Slip Number is required"
    if len(slip_num) != SLIP_NUMBER_LENGTH:
        return False, f"Scale Slip Number must be exactly {SLIP_NUMBER_LENGTH} digits"
    if not slip_num.isdigit():
        return False, "Scale Slip Number must contain only digits"
    return True, ""


def validate_numeric_field(value, field_name):
    """
    Validate and convert numeric field.
    
    Returns:
        (float_value, error_message) tuple
    """
    if not value:
        return None, ""
    try:
        return float(value), ""
    except ValueError:
        return None, f"{field_name} must be a numeric value"


# ========== REPORT FUNCTIONS ==========
def fetch_weekly_log_data(week_code=None, logger_id=None, start_date=None, end_date=None):
    """Fetch log data with optional filters."""

    # Build filter conditions for the CTEs
    filters = []
    params = []
    
    if week_code:
        filters.append("log_entry.Week_Code = %s")
        params.append(week_code)
    if logger_id:
        filters.append("log_entry.Logger_ID = %s")
        params.append(logger_id)
    if start_date and end_date:
        filters.append("log_entry.Scale_Date BETWEEN %s AND %s")
        params.append(start_date)
        params.append(end_date)
    elif start_date:
        filters.append("log_entry.Scale_Date >= %s")
        params.append(start_date)
    elif end_date:
        filters.append("log_entry.Scale_Date <= %s")
        params.append(end_date)
    
    # Build WHERE clause for CTEs
    where_clause = ""
    if filters:
        where_clause = "WHERE " + " AND ".join(filters)

    query = f"""
WITH ContractedScaleSlips AS (
    -- Identify which scale slips have contracts
    SELECT DISTINCT ScaleSlip
    FROM contracted
),
RankedEntries AS (
    SELECT 
        log_entry.ScaleSlip_ID,
        log_entry.Logger_ID,
        loggers.LoggerName,
        loggers.LoggerAddress,
        loggers.LoggerCity,
        loggers.LoggerState,
        loggers.LoggerZip,
        log_entry.Scale_Slip_Number,
        log_entry.Scale_Date,
        log_entry.Week_Code,
        log_entry.Size,
        log_entry.Species,
        log_entry.Cords,
        log_entry.Price,
        log_entry.Type,
        log_entry.Length,
        log_entry.Comments,
        contract_summary.Contract,
        contract_summary.Contract_ID,
        contract_summary.Contract_Cords,
        contract_summary.Contract_Price,
        contract_summary.Flat_Fee,
        contract_summary.Total_Contract_Cost,
        (log_entry.Price * log_entry.Cords) AS Logger_Cost,
        -- Mark if this scale slip has contracts (replaces Contracted flag)
        CASE WHEN css.ScaleSlip IS NOT NULL THEN 1 ELSE 0 END AS Has_Contract,
        -- Row number to identify first entry per slip (for contract deduction)
        ROW_NUMBER() OVER (
            PARTITION BY log_entry.Scale_Slip_Number
            ORDER BY log_entry.ScaleSlip_ID
        ) as row_num
    FROM log_entry
    LEFT JOIN loggers ON loggers.Logger_ID = log_entry.Logger_ID
    LEFT JOIN ContractedScaleSlips css ON log_entry.Scale_Slip_Number = css.ScaleSlip
    LEFT JOIN (
        SELECT 
            contracted.ScaleSlip,
            MAX(contract_type.Contract) AS Contract,
            MAX(contracted.Contract_ID) AS Contract_ID,
            SUM(contracted.Cords) AS Contract_Cords,
            AVG(contracted.Price) AS Contract_Price,
            SUM(COALESCE(contracted.Flat_Fee, 0)) AS Flat_Fee,
            SUM((contracted.Price * contracted.Cords) + COALESCE(contracted.Flat_Fee, 0)) AS Total_Contract_Cost
        FROM contracted
        LEFT JOIN contract_type ON contracted.Contract_ID = contract_type.Contract_ID
        GROUP BY contracted.ScaleSlip
    ) AS contract_summary ON log_entry.Scale_Slip_Number = contract_summary.ScaleSlip
    {where_clause}
),
ContractorEntries AS (
    -- Create separate rows for contractor work
    SELECT
        NULL AS ScaleSlip_ID,
        contracted.Logger_ID,
        loggers.LoggerName,
        loggers.LoggerAddress,
        loggers.LoggerCity,
        loggers.LoggerState,
        loggers.LoggerZip,
        contracted.ScaleSlip AS Scale_Slip_Number,
        le.Scale_Date,
        le.Week_Code,
        le.Size,
        le.Species,
        contracted.Cords,
        contracted.Price,
        contract_type.Contract AS Type,
        NULL AS Length,
        CONCAT(le_logger.LoggerName, ' - ', contract_type.Contract) AS Comments,
        contract_type.Contract,
        contracted.Contract_ID,
        contracted.Cords AS Contract_Cords,
        contracted.Price AS Contract_Price,
        contracted.Flat_Fee,
        (contracted.Price * contracted.Cords) + COALESCE(contracted.Flat_Fee, 0) AS Total_Contract_Cost,
        (contracted.Price * contracted.Cords) + COALESCE(contracted.Flat_Fee, 0) AS Logger_Cost,
        1 AS Has_Contract,
        999 AS row_num -- High number so it sorts after log entries
    FROM contracted
    INNER JOIN log_entry le ON contracted.ScaleSlip = le.Scale_Slip_Number
    LEFT JOIN loggers ON contracted.Logger_ID = loggers.Logger_ID
    LEFT JOIN loggers le_logger ON le.Logger_ID = le_logger.Logger_ID
    LEFT JOIN contract_type ON contracted.Contract_ID = contract_type.Contract_ID
    {where_clause.replace('log_entry.Logger_ID', 'le.Logger_ID').replace('log_entry.Week_Code', 'le.Week_Code').replace('log_entry.Scale_Date', 'le.Scale_Date')}
)
SELECT 
    ScaleSlip_ID,
    Logger_ID,
    LoggerName,
    LoggerAddress,
    LoggerCity,
    LoggerState,
    LoggerZip,
    Scale_Slip_Number,
    Scale_Date,
    Week_Code,
    Size,
    Species,
    Cords,
    Price,
    Type,
    Length,
    Comments,
    Contract,
    Contract_ID,
    Contract_Cords,
    Contract_Price,
    Flat_Fee,
    Logger_Cost,
    COALESCE(Total_Contract_Cost, 0) AS Contract_Cost,
    
    -- Net Logger Cost calculation
    CASE
        -- If this is a contractor entry (row_num = 999), show full contract cost
        WHEN row_num = 999 THEN 
           Logger_Cost
        -- If this is the FIRST log entry and there's a contract, deduct it
        WHEN Has_Contract = 1 AND row_num = 1 THEN 
            Logger_Cost - COALESCE(Total_Contract_Cost, 0)
        -- All other log entries with contracts, no deduction
        WHEN Has_Contract = 1 AND row_num > 1 THEN
            Logger_Cost
        -- No contract at all
        ELSE 
            Logger_Cost
    END AS Net_Logger_Cost,
    
    row_num,
    Has_Contract
    
FROM (
    SELECT * FROM RankedEntries
    UNION ALL
    SELECT * FROM ContractorEntries
) AS AllEntries
ORDER BY LoggerName, Scale_Slip_Number, row_num
"""

    return execute_query(query, tuple(params * 2))  # params * 2 because we use them in both CTEs

def generate_weekly_log_pdf(headers, data, week_code=None, logger_name=None, use_page_breaks=True):
    """Generate PDF report from log data."""
    
    pdf_filename = "Weekly_Log_Report.pdf"
    
    # Convert tuple data to dictionaries for easier access
    data_dicts = []
    for row in data:
        row_dict = {headers[i]: row[i] for i in range(len(headers))}
        data_dicts.append(row_dict)
    
    # Group by logger
    logger_summary = defaultdict(lambda: {
        'logger_name': '',
        'logger_address': '',
        'logger_city': '',
        'logger_state': '',
        'logger_zip': '',
        'total_net_cost': 0,
        'scale_slips': []
    })
        
    # Track which scale slips we've seen to show contract deduction only once
    seen_slips = {}

    for row in data_dicts:
        logger_id = row['Logger_ID']
        slip_num = row['Scale_Slip_Number']
        logger_name = row['LoggerName'] or 'Unknown'
        
        # Store logger info
        logger_summary[logger_id]['logger_name'] = row['LoggerName'] or 'Unknown'
        logger_summary[logger_id]['logger_address'] = row['LoggerAddress'] or ''
        logger_summary[logger_id]['logger_city'] = row['LoggerCity'] or ''
        logger_summary[logger_id]['logger_state'] = row['LoggerState'] or ''
        logger_summary[logger_id]['logger_zip'] = row['LoggerZip'] or ''
        
        # Determine if this is a contractor row (row_num = 999) or logger row
        row_num = row.get('row_num', 1)
        is_contractor_row = (row_num == 999)
        is_first_for_slip = slip_num not in seen_slips and not is_contractor_row
        
        # Get contract info
        contract_name = row.get('Contract', '')
        contract_cost = row.get('Contract_Cost', 0) or 0
        net_cost = row['Net_Logger_Cost'] or 0
        
        # Build comment
        comment = row['Comments'] or ''
        
        # If this is a contractor entry, the comment is already built in SQL
        # Format: "Logger Name - Contract Type"
        if is_contractor_row:
            # Comment already contains the proper format from SQL
            # No additional formatting needed
            pass
        
        # If this is the first non-contracted entry for this slip, show deduction
        elif is_first_for_slip and contract_cost > 0:
            # Find the contracted logger's name and contract type for this slip
            contracted_logger_name = None
            contracted_contract_name = None
            for check_row in data_dicts:
                check_row_num = check_row.get('row_num', 1)
                if check_row['Scale_Slip_Number'] == slip_num and check_row_num == 999:
                    contracted_logger_name = check_row['LoggerName']
                    contracted_contract_name = check_row.get('Contract', '')
                    break
            
            if contracted_logger_name:
                deduction_text = f"{contracted_logger_name}"
                if contracted_contract_name:
                    deduction_text += f" - {contracted_contract_name}"
                deduction_text += f" (${contract_cost:,.2f})"
                
                if comment:
                    comment += f"\n{deduction_text}"
                else:
                    comment = deduction_text
        
        # Mark slip as seen (only for non-contractor rows)
        if is_first_for_slip:
            seen_slips[slip_num] = True
    
        
        # Format date using centralized function
        formatted_date = format_date(row['Scale_Date'])
        
        # Store scale slip details
        logger_summary[logger_id]['scale_slips'].append({
            'date': formatted_date,
            'scale_slip': slip_num,
            'comments': comment.strip(),
            'type': row['Type'] or '',
            'species': row['Species'] or '',
            'size': row['Size'] or '',
            'cords': row['Cords'] or 0,
            'price': row['Price'] or 0,
            'cost': row['Logger_Cost'] or 0
        })
        
        # Sum net costs
        logger_summary[logger_id]['total_net_cost'] += net_cost

    # Sort scale slips by slip number within each logger
    for logger_id in logger_summary:
        logger_summary[logger_id]['scale_slips'].sort(key=lambda x: x['scale_slip'])

    
    # Create PDF
    doc = SimpleDocTemplate(pdf_filename, pagesize=landscape(letter),
                            rightMargin=30, leftMargin=30,
                            topMargin=18, bottomMargin=18)

    elements = []
    
    # Get standardized styles
    styles = get_report_styles()
    
    # Calculate week date range if week_code is provided
    week_display = week_code if week_code else "All Weeks"
    date_range_text = parse_week_code(week_code) if week_code else ""
    
    # Add title with date range
    title_text = f"Weekly Log Load Report - Week: {week_display}{date_range_text}"
    elements.append(Paragraph(title_text, styles['title']))
    
    # Add generated date
    elements.append(Paragraph(f"Generated: {format_datetime_now()}", styles['subtitle']))
    elements.append(Spacer(1, 0.5*inch))
    
    grand_total = 0
    
    # Process each logger
    sorted_loggers = sorted(logger_summary.items(), key=lambda x: x[1]['logger_name'])

    for logger_id, logger_data in sorted_loggers:

        # Build address string with commas
        address_parts = []
        if logger_data['logger_address']:
            address_parts.append(logger_data['logger_address'])
        if logger_data['logger_city']:
            address_parts.append(logger_data['logger_city'])
        if logger_data['logger_state']:
            address_parts.append(logger_data['logger_state'])
        if logger_data['logger_zip']:
            address_parts.append(logger_data['logger_zip'])

        # Combine name and address
        if address_parts:
            full_address = ', '.join(address_parts)
            logger_title = f"{logger_data['logger_name']}, {full_address}"
        else:
            logger_title = logger_data['logger_name']

        logger_header = Paragraph(logger_title, styles['section_header'])
        elements.append(logger_header)
        elements.append(Spacer(1, 0.05*inch))
                
        # Table data - header row
        table_data = [
            ['Scale Slip', 'Date', 'Comments', 'Type', 'Species', 'Size', 'Cords', 'Price', 'Cost']
        ]
        
        # Add scale slip rows
        for slip in logger_data['scale_slips']:
            # Wrap comments in Paragraph for multi-line support
            comment_para = Paragraph(slip['comments'], styles['comment']) if slip['comments'] else ''
            
            table_data.append([
                str(slip['scale_slip']),
                slip['date'],
                comment_para,
                slip['type'],
                slip['species'],
                slip['size'],
                f"{slip['cords']:.2f}",
                f"${slip['price']:.2f}",
                f"${slip['cost']:,.2f}"
            ])
        
        # Add total row
        table_data.append([
            '',
            '',
            '',
            '',
            '',
            '',
            '',
            'TOTAL:',
            f"${logger_data['total_net_cost']:,.2f}"
        ])
        
        # Create table
        t = Table(table_data, colWidths=[0.8*inch, 0.8*inch, 1.5*inch, 0.7*inch, 
                                          0.7*inch, 0.9*inch, 0.7*inch, 0.8*inch, 0.9*inch])
        
        # Use standardized table styles
        table_style = TableStyle(
            TABLE_HEADER_STYLE +
            [
                # Header row
                ('FONTSIZE', (0, 0), (-1, 0), 9),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 5),
                ('TOPPADDING', (0, 0), (-1, 0), 5),
                
                # Data rows
                ('BACKGROUND', (0, 1), (-1, -2), colors.beige),
                ('TEXTCOLOR', (0, 1), (-1, -2), colors.black),
                ('ALIGN', (6, 1), (-1, -2), 'RIGHT'),
                ('FONTNAME', (0, 1), (-1, -2), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -2), 8),
                ('ROWBACKGROUNDS', (0, 1), (-1, -2), [COLORS['white'], COLORS['table_alt']]),
                
                # Total row
                ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#d4d4d4')),
                ('TEXTCOLOR', (0, -1), (-1, -1), colors.black),
                ('ALIGN', (0, -1), (-1, -1), 'RIGHT'),
                ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
                ('FONTSIZE', (0, -1), (-1, -1), 9),
                ('TOPPADDING', (0, -1), (-1, -1), 5),
                ('BOTTOMPADDING', (0, -1), (-1, -1), 5),
                
                # Grid
                ('GRID', (0, 0), (-1, -1), 0.5, COLORS['border_gray']),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ]
        )
        
        t.setStyle(table_style)
        
        elements.append(t)
        elements.append(Spacer(1, 0.3*inch))
        
        grand_total += logger_data['total_net_cost']
        
        # Add page break after each logger if enabled (except the last one)
        if use_page_breaks and logger_id != sorted_loggers[-1][0]:
            elements.append(PageBreak())
    
    # Grand Total
    grand_total_data = [
        ['GRAND TOTAL:', f"${grand_total:,.2f}"]
    ]
    
    grand_total_table = Table(grand_total_data, colWidths=[6*inch, 2*inch])
    grand_total_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), COLORS['primary_green']),
        ('TEXTCOLOR', (0, 0), (-1, -1), COLORS['whitesmoke']),
        ('ALIGN', (0, 0), (0, 0), 'RIGHT'),
        ('ALIGN', (1, 0), (1, 0), 'RIGHT'),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 12),
        ('TOPPADDING', (0, 0), (-1, -1), 12),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
    ]))
    
    elements.append(grand_total_table)
    
    # Build PDF
    doc.build(elements)
    
    print(f"✅ PDF report generated successfully: {pdf_filename}")
    
    # Open PDF automatically (Windows)
    try:
        os.startfile(pdf_filename)
    except AttributeError:
        pass  # Not Windows
    
    return logger_summary


def weekly_log_report(week_code=None, logger_id=None, use_page_breaks=True, start_date=None, end_date=None):
    """Generate weekly log report."""
    headers, data = fetch_weekly_log_data(week_code, logger_id, start_date, end_date)
    
    if not data:
        messagebox.showinfo("No Data", "No records found for this selection.")
        return

    # Get logger name if filtering by logger
    logger_name = None
    if logger_id:
        _, result = execute_query(
            "SELECT LoggerName FROM loggers WHERE Logger_ID = %s", 
            (logger_id,)
        )
        if result:
            logger_name = result[0][0]

    # Determine report title suffix
    if start_date and end_date:
        date_range = f"{start_date} to {end_date}"
        generate_weekly_log_pdf(headers, data, date_range, logger_name, use_page_breaks)
    else:
        generate_weekly_log_pdf(headers, data, week_code, logger_name, use_page_breaks)


def fetch_logger_summary_data(start_date=None, end_date=None, logger_id=None, week_code=None):
    """Fetch aggregated logger summary data by species, type, and price."""
    
    query = """
SELECT 
    log_entry.Logger_ID,
    loggers.LoggerName,
    log_entry.Species,
    log_entry.Type,
    log_entry.Price,
    SUM(log_entry.Cords) AS Total_Cords,
    SUM(log_entry.Price * log_entry.Cords) AS Total_Cost
FROM
    loggers
    RIGHT JOIN log_entry ON loggers.Logger_ID = log_entry.Logger_ID
"""
    
    filters = []
    params = []
    
    if start_date:
        filters.append("log_entry.Scale_Date >= %s")
        params.append(start_date)
    if end_date:
        filters.append("log_entry.Scale_Date <= %s")
        params.append(end_date)
    if logger_id:
        filters.append("log_entry.Logger_ID = %s")
        params.append(logger_id)
    if week_code:
        filters.append("log_entry.Week_Code = %s")
        params.append(week_code)
    
    if filters:
       query += " WHERE " + " AND ".join(filters)
    
    query += """
GROUP BY 
    log_entry.Logger_ID,
    loggers.LoggerName,
    log_entry.Species,
    log_entry.Type,
    log_entry.Price
ORDER BY 
    loggers.LoggerName,
    log_entry.Species,
    log_entry.Type,
    log_entry.Price
"""
    
    return execute_query(query, tuple(params))

def generate_logger_summary_pdf(headers, data, filter_description=None, logger_name=None):
    """Generate logger summary report grouped by species, type, and price."""
    
    pdf_filename = "Logger_Summary_Report.pdf"
    
    # Convert tuple data to dictionaries
    data_dicts = []
    for row in data:
        row_dict = {headers[i]: row[i] for i in range(len(headers))}
        data_dicts.append(row_dict)
    
    # Group data by logger, then species, then type
    from collections import defaultdict
    logger_summary = defaultdict(lambda: {
        'logger_name': '',
        'species': defaultdict(lambda: {
            'total_cords': 0,
            'types': defaultdict(lambda: {
                'total_cords': 0,
                'price_groups': []
            })
        })
    })
    
    for row in data_dicts:
        logger_id = row['Logger_ID']
        species = row['Species'] or 'Unknown'
        log_type = row['Type'] or 'Unknown'
        price = row['Price'] or 0
        cords = row['Total_Cords'] or 0
        cost = row['Total_Cost'] or 0
        
        logger_summary[logger_id]['logger_name'] = row['LoggerName'] or 'Unknown'
        logger_summary[logger_id]['species'][species]['total_cords'] += cords
        logger_summary[logger_id]['species'][species]['types'][log_type]['total_cords'] += cords
        logger_summary[logger_id]['species'][species]['types'][log_type]['price_groups'].append({
            'cords': cords,
            'price': price,
            'cost': cost
        })
    
    # Create PDF
    doc = SimpleDocTemplate(pdf_filename, pagesize=letter,
                            rightMargin=30, leftMargin=30,
                            topMargin=30, bottomMargin=18)
    
    elements = []
    
    # Get standardized styles
    styles = get_report_styles()
    
    # Add header
    header_text = f"COST and CORDS by LOGGER<br/>{get_company_header()}"
    elements.append(Paragraph(header_text, styles['title']))
    
    # Add generated date
    elements.append(Paragraph(f"Generated: {format_datetime_now()}", styles['subtitle']))
    
    # Date range or filter description
    if filter_description:
        # Check if filter_description contains a week code
        if filter_description.startswith("Week "):
            week_code = filter_description.replace("Week ", "").strip()
            date_range = f"Week {week_code}{parse_week_code(week_code)}"
            elements.append(Paragraph(date_range, styles['subtitle']))
        else:
            date_range = f"For Period: {filter_description}"
            elements.append(Paragraph(date_range, styles['subtitle']))
    
    elements.append(Spacer(1, 0.05*inch))
    
    # Grand totals
    grand_total_cords = 0
    grand_total_cost = 0

    # Process each logger
    sorted_loggers = sorted(logger_summary.items(), key=lambda x: x[1]['logger_name'])

    for logger_id, logger_data in sorted_loggers:
        
        # Logger name
        elements.append(Paragraph(logger_data['logger_name'], styles['section_header']))
        elements.append(Spacer(1, 0.05*inch))
        
        # Track logger totals for summary (NO DETAIL TABLE)
        logger_species_summary = defaultdict(float)
        logger_type_price_summary = defaultdict(lambda: {'cords': 0, 'total': 0})
        
        # Build summary data (without creating detail table)
        for species, species_data in sorted(logger_data['species'].items()):
            species_total_cords = float(species_data['total_cords'])
            grand_total_cords += species_total_cords
            logger_species_summary[species] += species_total_cords
            
            for log_type, type_data in sorted(species_data['types'].items()):
                for price_group in type_data['price_groups']:
                    cords = float(price_group['cords'])
                    price = float(price_group['price'])
                    cost = float(price_group['cost'])
                    
                    key = f"{log_type}|{price}"
                    logger_type_price_summary[key]['cords'] += cords
                    logger_type_price_summary[key]['total'] += cost
                    grand_total_cost += cost
        
        # Summary by Type and Price
        summary_data = [['Type', 'Price', 'Total Cords', 'Total Cost']]
        
        for key in sorted(logger_type_price_summary.keys()):
            parts = key.split('|')
            log_type = parts[0]
            price = float(parts[1])
            cords = logger_type_price_summary[key]['cords']
            total = logger_type_price_summary[key]['total']
            
            summary_data.append([
                log_type,
                f"${price:.2f}",
                f"{cords:.2f}",
                f"${total:,.2f}"
            ])
        
        summary_table = Table(summary_data, colWidths=[1.5*inch, 1*inch, 1.5*inch, 1.5*inch])
        
        # Use standardized table styles
        summary_style = TableStyle(
            TABLE_HEADER_STYLE +
            [
                ('FONTSIZE', (0, 0), (-1, -1), 9),
                ('ALIGN', (0, 1), (0, -1), 'LEFT'),
                ('ALIGN', (1, 1), (-1, -1), 'RIGHT'),
                ('TOPPADDING', (0, 0), (-1, -1), 1),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 1),
            ] +
            TABLE_DATA_STYLE
        )
        summary_table.setStyle(summary_style)
        
        elements.append(summary_table)
        elements.append(Spacer(1, 0.05*inch))
        
        # Summary by Species
        species_data = [['Species', 'Total Cords']]
        
        for species in sorted(logger_species_summary.keys()):
            species_data.append([
                species,
                f"{logger_species_summary[species]:.2f}"
            ])
        
        species_table = Table(species_data, colWidths=[3*inch, 2.5*inch])
        
        # Use standardized table styles
        species_style = TableStyle(
            TABLE_HEADER_STYLE +
            [
                ('FONTSIZE', (0, 0), (-1, -1), 9),
                ('ALIGN', (0, 1), (0, -1), 'LEFT'),
                ('ALIGN', (1, 1), (1, -1), 'RIGHT'),
                ('TOPPADDING', (0, 0), (-1, -1), 1),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 1),
            ] +
            TABLE_DATA_STYLE
        )
        species_table.setStyle(species_style)
        
        elements.append(species_table)
        elements.append(Spacer(1, 0.1*inch))

        # LOGGER TOTAL
        logger_total_cords = sum(logger_species_summary.values())
        logger_total_cost = sum(item['total'] for item in logger_type_price_summary.values())

        logger_total_data = [
            ['Logger Total Cords', 'Logger Total Cost'],
            [f'{logger_total_cords:.2f}', f'${logger_total_cost:,.2f}']
        ]

        logger_total_table = Table(logger_total_data, colWidths=[2.75*inch, 2.75*inch])
        logger_total_table.setStyle(TableStyle([
            # Header row
            ('BACKGROUND', (0, 0), (-1, 0), COLORS['primary_green']),
            ('TEXTCOLOR', (0, 0), (-1, 0), COLORS['whitesmoke']),
            ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('TOPPADDING', (0, 0), (-1, 0), 4),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 4),
            
            # Data row
            ('BACKGROUND', (0, 1), (-1, 1), colors.HexColor('#d4f4dd')),
            ('TEXTCOLOR', (0, 1), (-1, 1), colors.black),
            ('ALIGN', (0, 1), (-1, 1), 'CENTER'),
            ('FONTNAME', (0, 1), (-1, 1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 1), (-1, 1), 10),
            ('TOPPADDING', (0, 1), (-1, 1), 1),
            ('BOTTOMPADDING', (0, 1), (-1, 1), 1),
            
            ('GRID', (0, 0), (-1, -1), 0.5, COLORS['border_gray']),
        ]))

        elements.append(logger_total_table)
        elements.append(Spacer(1, 0.1*inch))

    # After all loggers are processed, add grand total section
    elements.append(Spacer(1, 0.1*inch))

    # Grand Total Title
    grand_total_title = Paragraph("<b>GRAND TOTALS</b>", styles['title'])
    elements.append(grand_total_title)
    elements.append(Spacer(1, 0.1*inch))

    # Grand Total Table
    grand_total_data = [
        ['Total Cords', 'Total Cost'],
        [f'{grand_total_cords:.2f}', f'${grand_total_cost:,.2f}']
    ]

    grand_total_table = Table(grand_total_data, colWidths=[3*inch, 3*inch])
    grand_total_table.setStyle(TableStyle([
        # Header row
        ('BACKGROUND', (0, 0), (-1, 0), COLORS['primary_green']),
        ('TEXTCOLOR', (0, 0), (-1, 0), COLORS['whitesmoke']),
        ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('TOPPADDING', (0, 0), (-1, 0), 5),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 5),
        
        # Data row
        ('BACKGROUND', (0, 1), (-1, 1), colors.HexColor('#d4f4dd')),
        ('TEXTCOLOR', (0, 1), (-1, 1), colors.black),
        ('ALIGN', (0, 1), (-1, 1), 'CENTER'),
        ('FONTNAME', (0, 1), (-1, 1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 1), (-1, 1), 11),
        ('TOPPADDING', (0, 1), (-1, 1), 2),
        ('BOTTOMPADDING', (0, 1), (-1, 1), 2),
        
        ('GRID', (0, 0), (-1, -1), 1, COLORS['border_gray']),
    ]))

    elements.append(grand_total_table)
        
    # Build PDF
    doc.build(elements)
    
    print(f"✅ Logger summary report generated: {pdf_filename}")
    
    # Open PDF automatically (Windows)
    try:
        os.startfile(pdf_filename)
    except AttributeError:
        pass

def logger_summary_report(start_date=None, end_date=None, logger_id=None, week_code=None):
    """Generate logger summary report."""
    headers, data = fetch_logger_summary_data(start_date, end_date, logger_id, week_code)
    
    if not data:
        messagebox.showinfo("No Data", "No records found for this selection.")
        return
    
    # Build filter description for title
    filter_desc = None
    if week_code:
        filter_desc = f"Week {week_code}"
    elif start_date and end_date:
        filter_desc = f"{start_date} to {end_date}"
    
    generate_logger_summary_pdf(headers, data, filter_desc)

def fetch_contract_summary_data(start_date=None, end_date=None, logger_id=None, week_code=None):
    """Fetch aggregated contract summary data by species, type, and price."""
    
    query = """
SELECT 
    contracted.Logger_ID,
    loggers.LoggerName,
    log_entry.Week_Code,
    contracted.ScaleSlip,
    contracted.Species,
    contracted.Type,
    contracted.Price,
    contracted.Flat_Fee,
    contracted.id_contracted,
    contract_type.Contract,
    contract_type.Contract_ID,
    SUM(contracted.Cords) AS Total_Cords,
    SUM(
        CASE 
            WHEN contracted.Flat_Fee IS NOT NULL AND contracted.Flat_Fee > 0
                THEN contracted.Flat_Fee
            ELSE contracted.Price * contracted.Cords
        END
    ) AS Total_Cost
FROM contracted
LEFT JOIN loggers
    ON loggers.Logger_ID = contracted.Logger_ID
LEFT JOIN log_entry 
    ON contracted.ScaleSlip = log_entry.Scale_Slip_Number
LEFT JOIN contract_type 
    ON contracted.Contract_ID = contract_type.Contract_ID
"""
    
    filters = []
    params = []
    
    if start_date:
        filters.append("log_entry.Scale_Date >= %s")
        params.append(start_date)
    if end_date:
        filters.append("log_entry.Scale_Date <= %s")
        params.append(end_date)
    if logger_id:
        filters.append("contracted.Logger_ID = %s")
        params.append(logger_id)
    if week_code:
        filters.append("log_entry.Week_Code = %s")
        params.append(week_code)

    # Add WHERE only if filters exist
    if filters:
        query += " WHERE " + " AND ".join(filters)

    # ONE correct GROUP BY
    query += """
GROUP BY 
    contracted.Logger_ID,
    loggers.LoggerName,
    log_entry.Week_Code,
    contracted.ScaleSlip,
    contracted.Species,
    contracted.Type,
    contracted.Price,
    contracted.Flat_Fee,
    contracted.id_contracted,
    contract_type.Contract,
    contract_type.Contract_ID
ORDER BY 
    loggers.LoggerName,
    contracted.Species,
    contracted.Type,
    contracted.Price;
"""

    return execute_query(query, tuple(params))


def generate_contract_summary_pdf(headers, data, filter_description=None):
    """Generate contract summary report grouped by species, type, and price."""
    
    from reportlab.lib.pagesizes import letter, landscape
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib import colors
    from reportlab.lib.units import inch
    from collections import defaultdict
    
    pdf_filename = "Contract_Summary_Report.pdf"
    
    # Convert tuple data to dictionaries
    data_dicts = []
    for row in data:
        row_dict = {headers[i]: row[i] for i in range(len(headers))}
        data_dicts.append(row_dict)
    
    # Group data by logger, then contract, then species, then type
    logger_summary = defaultdict(lambda: {
        'logger_name': '',
        'contracts': defaultdict(lambda: {
            'contract_name': '',
            'species': defaultdict(lambda: {
                'total_cords': 0,
                'types': defaultdict(lambda: {
                    'total_cords': 0,
                    'price_groups': []
                })
            })
        })
    })
    
    for row in data_dicts:
        logger_id = row['Logger_ID']
        species = row['Species'] or 'Unknown'
        log_type = row['Type'] or 'Unknown'
        contract_type = row['Contract'] or 'Unknown'
        price = row['Price'] or 0
        cords = row['Total_Cords'] or 0
        cost = row['Total_Cost'] or 0

        logger_summary[logger_id]['logger_name'] = row['LoggerName'] or 'Unknown'
        contract_section = logger_summary[logger_id]['contracts'][contract_type]
        contract_section['contract_name'] = contract_type
        
        # Add to species totals
        contract_section['species'][species]['total_cords'] += cords
        
        # Add to type totals
        contract_section['species'][species]['types'][log_type]['total_cords'] += cords
        contract_section['species'][species]['types'][log_type]['price_groups'].append({
            'price': price,
            'cords': cords,
            'cost': cost,
            'scale_slip': row['ScaleSlip'],
            'week_code': row['Week_Code']
        })
    
    # Create PDF
    doc = SimpleDocTemplate(pdf_filename, pagesize=landscape(letter))
    elements = []
    styles = getSampleStyleSheet()
    
    # Title
    title_text = "Contract Summary Report"
    if filter_description:
        title_text += f" - {filter_description}"
    title = Paragraph(f"<b>{title_text}</b>", styles['Title'])
    elements.append(title)
    elements.append(Spacer(1, 0.3*inch))
    
    # Build report content
    grand_total_cords = 0
    grand_total_cost = 0
    
    for logger_id in sorted(logger_summary.keys()):
        logger_data = logger_summary[logger_id]
        logger_name = logger_data['logger_name']
        
        # Logger header
        logger_header = Paragraph(f"<b>Logger: {logger_name}</b>", styles['Heading2'])
        elements.append(logger_header)
        elements.append(Spacer(1, 0.1*inch))
        
        logger_total_cords = 0
        logger_total_cost = 0
        
        for contract_name in sorted(logger_data['contracts'].keys()):
            contract_data = logger_data['contracts'][contract_name]
            
            # Contract header
            contract_header = Paragraph(f"<b>Contract: {contract_name}</b>", styles['Heading3'])
            elements.append(contract_header)
            elements.append(Spacer(1, 0.05*inch))
            
            # Build table data
            table_data = [['Species', 'Type', 'Price', 'Cords', 'Cost', 'Scale Slip', 'Week']]
            
            contract_total_cords = 0
            contract_total_cost = 0
            
            for species in sorted(contract_data['species'].keys()):
                species_data = contract_data['species'][species]
                
                for log_type in sorted(species_data['types'].keys()):
                    type_data = species_data['types'][log_type]
                    
                    for price_group in type_data['price_groups']:
                        table_data.append([
                            species,
                            log_type,
                            f"${price_group['price']:.2f}",
                            f"{price_group['cords']:.2f}",
                            f"${price_group['cost']:.2f}",
                            price_group['scale_slip'] or 'N/A',
                            price_group['week_code'] or 'N/A'
                        ])
                        contract_total_cords += price_group['cords']
                        contract_total_cost += price_group['cost']
            
            # Contract totals
            table_data.append([
                '', '', 'Contract Total:', 
                f"{contract_total_cords:.2f}", 
                f"${contract_total_cost:.2f}",
                '', ''
            ])
            
            logger_total_cords += contract_total_cords
            logger_total_cost += contract_total_cost
            
            # Create table
            table = Table(table_data)
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, -1), (-1, -1), colors.lightgrey),
                ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            elements.append(table)
            elements.append(Spacer(1, 0.2*inch))
        
        # Logger totals
        logger_totals = Paragraph(
            f"<b>Logger Total - Cords: {logger_total_cords:.2f}, Cost: ${logger_total_cost:.2f}</b>",
            styles['Normal']
        )
        elements.append(logger_totals)
        elements.append(Spacer(1, 0.3*inch))
        
        grand_total_cords += logger_total_cords
        grand_total_cost += logger_total_cost
    
    # Grand totals
    grand_totals = Paragraph(
        f"<b>Grand Total - Cords: {grand_total_cords:.2f}, Cost: ${grand_total_cost:.2f}</b>",
        styles['Heading2']
    )
    elements.append(grand_totals)
    
    # Build PDF
    doc.build(elements)
    
    messagebox.showinfo("Success", f"Report generated: {pdf_filename}")
    os.startfile(pdf_filename)


def contract_summary_report(start_date=None, end_date=None, logger_id=None, week_code=None):
    """Generate contract summary report."""
    headers, data = fetch_contract_summary_data(start_date, end_date, logger_id, week_code)
    
    if not data:
        messagebox.showinfo("No Data", "No contract records found for this selection.")
        return
    
    # Build filter description for title
    filter_desc = None
    if week_code:
        filter_desc = f"Week {week_code}"
    elif start_date and end_date:
        filter_desc = f"{start_date} to {end_date}"
    
    generate_contract_summary_pdf(headers, data, filter_desc)

def fetch_cords_summary_data(start_date=None, end_date=None, week_code=None):
    """Fetch aggregated cords data by type and species."""
    
    query = """
SELECT 
    log_entry.Type,
    log_entry.Species,
    SUM(log_entry.Cords) AS Total_Cords
FROM
    log_entry
"""
    
    filters = []  
    params = []
    
    if start_date:
        filters.append("log_entry.Scale_Date >= %s")
        params.append(start_date)
    if end_date:
        filters.append("log_entry.Scale_Date <= %s")
        params.append(end_date)
    if week_code:
        filters.append("log_entry.Week_Code = %s")
        params.append(week_code)
    
    query += " WHERE " + " AND ".join(filters)
    
    query += """
GROUP BY 
    log_entry.Type,
    log_entry.Species
ORDER BY 
    log_entry.Type,
    log_entry.Species
"""
    
    return execute_query(query, tuple(params))

def generate_cords_summary_pdf(headers, data, filter_description=None):
    """Generate simple cords summary report by type and species."""
    
    pdf_filename = "Cords_Summary_Report.pdf"
    
    # Convert tuple data to dictionaries
    data_dicts = []
    for row in data:
        row_dict = {headers[i]: row[i] for i in range(len(headers))}
        data_dicts.append(row_dict)
    
    # Create PDF
    doc = SimpleDocTemplate(pdf_filename, pagesize=letter,
                            rightMargin=30, leftMargin=30,
                            topMargin=30, bottomMargin=18)
    
    elements = []
    
    # Get standardized styles
    styles = get_report_styles()
    
    # Add header
    header_text = f"CORDS SUMMARY REPORT<br/>{get_company_header()}"
    elements.append(Paragraph(header_text, styles['title']))
    
    # Add generated date
    elements.append(Paragraph(f"Generated: {format_datetime_now()}", styles['subtitle']))
    
    # Date range or filter description
    if filter_description:
        # Check if filter_description contains a week code
        if filter_description.startswith("Week "):
            week_code = filter_description.replace("Week ", "").strip()
            date_range = f"Week {week_code}{parse_week_code(week_code)}"
            elements.append(Paragraph(date_range, styles['subtitle']))
        else:
            date_range = f"For Period: {filter_description}"
            elements.append(Paragraph(date_range, styles['subtitle']))
    
    elements.append(Spacer(1, 0.2*inch))
    
    # Build table
    table_data = [['Type', 'Species', 'Total Cords']]
    
    total_cords = 0
    
    for row in data_dicts:
        log_type = row.get('Type') or 'Unknown'
        species = row.get('Species') or 'Unknown'
        cords = float(row.get('Total_Cords') or 0)
        
        table_data.append([
            log_type,
            species,
            f"{cords:.2f}"
        ])
        
        total_cords += cords
    
    # Add total row
    table_data.append([
        'TOTAL',
        '',
        f"{total_cords:.2f}"
    ])
    
    # Create table
    col_widths = [2*inch, 2.5*inch, 2*inch]
    t = Table(table_data, colWidths=col_widths, repeatRows=1)
    
    # Use the standardized table styles
    table_style = TableStyle(
        TABLE_HEADER_STYLE +
        [
            # Header row - adjust font size
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            
            # Data rows
            ('FONTSIZE', (0, 1), (-1, -2), 9),
            ('ALIGN', (0, 1), (1, -2), 'LEFT'),
            ('ALIGN', (2, 1), (2, -2), 'RIGHT'),
        ] +
        TABLE_DATA_STYLE +
        TABLE_TOTAL_STYLE +
        [
            # Total row - adjust alignment
            ('FONTSIZE', (0, -1), (-1, -1), 10),
            ('ALIGN', (0, -1), (0, -1), 'LEFT'),
            ('ALIGN', (2, -1), (2, -1), 'RIGHT'),
        ]
    )
    
    t.setStyle(table_style)
    
    elements.append(t)
    
    # Build PDF
    doc.build(elements)
    
    print(f"✅ Cords summary report generated: {pdf_filename}")
    
    # Open PDF automatically
    try:
        os.startfile(pdf_filename)
    except AttributeError:
        pass

def cords_summary_report(start_date=None, end_date=None, week_code=None):
    """Generate cords summary report."""
    headers, data = fetch_cords_summary_data(start_date, end_date, week_code)
    
    if not data:
        messagebox.showinfo("No Data", "No records found for this selection.")
        return
    
    # Build filter description for title
    filter_desc = None
    if week_code:
        filter_desc = f"Week {week_code}"
    elif start_date and end_date:
        filter_desc = f"{start_date} to {end_date}"
    
    generate_cords_summary_pdf(headers, data, filter_desc)

def fetch_audit_report_data(week_code=None, logger_id=None, start_date=None, end_date=None):
    """Fetch summarized audit data with totals only."""
    
    # Build filter conditions
    filters = []
    params = []
    
    if week_code:
        filters.append("log_entry.Week_Code = %s")
        params.append(week_code)
    if logger_id:
        filters.append("log_entry.Logger_ID = %s")
        params.append(logger_id)
    if start_date and end_date:
        filters.append("log_entry.Scale_Date BETWEEN %s AND %s")
        params.append(start_date)
        params.append(end_date)
    elif start_date:
        filters.append("log_entry.Scale_Date >= %s")
        params.append(start_date)
    elif end_date:
        filters.append("log_entry.Scale_Date <= %s")
        params.append(end_date)
    
    # Build WHERE clause
    where_clause = ""
    if filters:
        where_clause = "WHERE " + " AND ".join(filters)
    
    query = f"""
WITH ContractedScaleSlips AS (
    SELECT DISTINCT ScaleSlip
    FROM contracted
),
LoggerEntries AS (
    SELECT 
        log_entry.Logger_ID,
        loggers.LoggerName,
        log_entry.Scale_Slip_Number,
        log_entry.Cords,
        (log_entry.Price * log_entry.Cords) AS Logger_Cost,
        CASE WHEN css.ScaleSlip IS NOT NULL THEN 1 ELSE 0 END AS Has_Contract,
        ROW_NUMBER() OVER (
            PARTITION BY log_entry.Scale_Slip_Number
            ORDER BY log_entry.ScaleSlip_ID
        ) as row_num
    FROM log_entry
    LEFT JOIN loggers ON loggers.Logger_ID = log_entry.Logger_ID
    LEFT JOIN ContractedScaleSlips css ON log_entry.Scale_Slip_Number = css.ScaleSlip
    {where_clause}
),
ContractCosts AS (
    SELECT 
        log_entry.Scale_Slip_Number,
        SUM((contracted.Price * contracted.Cords) + COALESCE(contracted.Flat_Fee, 0)) AS Total_Contract_Cost
    FROM log_entry
    INNER JOIN contracted ON log_entry.Scale_Slip_Number = contracted.ScaleSlip
    {where_clause}
    GROUP BY log_entry.Scale_Slip_Number
)
SELECT 
    le.Logger_ID,
    le.LoggerName,
    SUM(le.Cords) AS Total_Cords,
    SUM(
        CASE
            WHEN le.Has_Contract = 1 AND le.row_num = 1 THEN 
                le.Logger_Cost - COALESCE(cc.Total_Contract_Cost, 0)
            ELSE 
                le.Logger_Cost
        END
    ) AS Net_Total_Cost
FROM LoggerEntries le
LEFT JOIN ContractCosts cc ON le.Scale_Slip_Number = cc.Scale_Slip_Number
GROUP BY le.Logger_ID, le.LoggerName
ORDER BY le.LoggerName
"""
    
    return execute_query(query, tuple(params * 2) if params else None)


def generate_audit_report_pdf(headers, data, week_code=None, logger_name=None, start_date=None, end_date=None):
    """Generate simplified audit PDF report showing only logger totals."""
    
    pdf_filename = "Audit_Report.pdf"
    
    # Create PDF
    doc = SimpleDocTemplate(pdf_filename, pagesize=letter,
                            rightMargin=72, leftMargin=72,
                            topMargin=72, bottomMargin=18)
    
    elements = []
    
    # Get standardized styles
    styles = get_report_styles()
    
    # Build title based on filters
    if start_date and end_date:
        title_text = f"Audit Report - {start_date} to {end_date}"
    elif week_code:
        date_range_text = parse_week_code(week_code) if week_code else ""
        title_text = f"Audit Report - Week: {week_code}{date_range_text}"
    else:
        title_text = "Audit Report - All Records"
    
    elements.append(Paragraph(title_text, styles['title']))
    elements.append(Paragraph(f"Generated: {format_datetime_now()}", styles['subtitle']))
    elements.append(Spacer(1, 0.5*inch))
    
    # Table data - header row
    table_data = [
        ['Logger Name', 'Total Cords', 'Net Total Cost']
    ]
    
    # Add data rows
    grand_total_cords = 0
    grand_total_cost = 0
    
    for row in data:
        logger_name = row[1] or 'Unknown'
        total_cords = row[2] or 0
        net_cost = row[3] or 0
        
        table_data.append([
            logger_name,
            f"{total_cords:,.2f}",
            f"${net_cost:,.2f}"
        ])
        
        grand_total_cords += total_cords
        grand_total_cost += net_cost
    
    # Add totals row
    table_data.append([
        'GRAND TOTAL:',
        f"{grand_total_cords:,.2f}",
        f"${grand_total_cost:,.2f}"
    ])
    
    # Create table
    t = Table(table_data, colWidths=[4*inch, 1.5*inch, 1.5*inch])
    
    # Apply styles
    table_style = TableStyle(
        TABLE_HEADER_STYLE +
        [
            # Header row
            ('FONTSIZE', (0, 0), (-1, 0), 11),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
            ('TOPPADDING', (0, 0), (-1, 0), 8),
            
            # Data rows
            ('BACKGROUND', (0, 1), (-1, -2), colors.beige),
            ('TEXTCOLOR', (0, 1), (-1, -2), colors.black),
            ('ALIGN', (1, 1), (-1, -2), 'RIGHT'),
            ('FONTNAME', (0, 1), (-1, -2), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -2), 10),
            ('ROWBACKGROUNDS', (0, 1), (-1, -2), [COLORS['white'], COLORS['table_alt']]),
            ('TOPPADDING', (0, 1), (-1, -2), 6),
            ('BOTTOMPADDING', (0, 1), (-1, -2), 6),
            
            # Total row
            ('BACKGROUND', (0, -1), (-1, -1), COLORS['primary_green']),
            ('TEXTCOLOR', (0, -1), (-1, -1), COLORS['whitesmoke']),
            ('ALIGN', (0, -1), (-1, -1), 'RIGHT'),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, -1), (-1, -1), 12),
            ('TOPPADDING', (0, -1), (-1, -1), 10),
            ('BOTTOMPADDING', (0, -1), (-1, -1), 10),
            
            # Grid
            ('GRID', (0, 0), (-1, -1), 1, COLORS['border_gray']),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]
    )
    
    t.setStyle(table_style)
    elements.append(t)
    
    # Build PDF
    doc.build(elements)
    
    print(f"✅ PDF report generated successfully: {pdf_filename}")
    
    # Open PDF automatically (Windows)
    try:
        os.startfile(pdf_filename)
    except AttributeError:
        pass  # Not Windows
    
    return pdf_filename


def audit_report(week_code=None, logger_id=None, start_date=None, end_date=None):
    """Generate audit report with totals only."""
    headers, data = fetch_audit_report_data(week_code, logger_id, start_date, end_date)
    
    if not data:
        messagebox.showinfo("No Data", "No records found for this selection.")
        return
    
    generate_audit_report_pdf(headers, data, week_code, logger_id, start_date, end_date)

# ========== UI WINDOW for Reports ==========
def reports_db(parent=None):
    """Show the reports dashboard."""
    window = ReportsDashboardWindow(
        parent,
        load_loggers,
        load_weeks,
        weekly_log_report,
        logger_summary_report,
        contract_summary_report,
        cords_summary_report,
        audit_report
    )

#---Slip and Logger Forms-----#

def fetch_all_scale_slips():
    """Fetch all scale slip records from the database with logger names and contract types."""
    query = """
SELECT 
    log_entry.ScaleSlip_ID,
    loggers.LoggerName,
    log_entry.Scale_Slip_Number,
    log_entry.Scale_Date,
    log_entry.Week_Code,
    log_entry.Size,
    log_entry.Species,
    log_entry.Cords,
    log_entry.Price,
    log_entry.Type,
    log_entry.Length,
    log_entry.Comments,
    GROUP_CONCAT(DISTINCT contract_type.Contract SEPARATOR ', ') AS Contract
FROM log_entry
LEFT JOIN loggers ON log_entry.Logger_ID = loggers.Logger_ID
LEFT JOIN contracted ON log_entry.Scale_Slip_Number = contracted.ScaleSlip
LEFT JOIN contract_type ON contracted.Contract_ID = contract_type.Contract_ID
GROUP BY 
    log_entry.ScaleSlip_ID,
    loggers.LoggerName,
    log_entry.Scale_Slip_Number,
    log_entry.Scale_Date,
    log_entry.Week_Code,
    log_entry.Size,
    log_entry.Species,
    log_entry.Cords,
    log_entry.Price,
    log_entry.Type,
    log_entry.Length,
    log_entry.Comments
ORDER BY log_entry.Scale_Date DESC, log_entry.ScaleSlip_ID DESC
"""

    headers, data = execute_query(query)
    
    # Remove ScaleSlip_ID from headers (but keep it in data)
    display_headers = [h for h in headers if h != 'ScaleSlip_ID']
    
    return headers, data, display_headers

def view_slip_records(parent=None):
    """Show the view slip records window."""
    window = ViewSlipRecordsWindow(parent, fetch_all_scale_slips, execute_query, load_loggers)


def view_loggers(parent=None):
    """Show the view loggers window."""
    window = ViewLoggersWindow(parent, execute_query)

def add_logger(parent=None):
    """Show the add logger form."""
    form = AddLoggerForm(parent, execute_query)


def enter_contract_info(prefill_contract=None, prefill_slip=None):
    """Show the enter contract information form."""
    form = EnterContractInfoForm(
        None,  # parent
        execute_query,
        load_loggers,
        load_contracts,
        load_species,
        load_logtypes,
        load_length,
        load_size,
        validate_slip_number,
        validate_numeric_field,
        CONTRACT_NONE_OPTION,
        prefill_contract,
        prefill_slip
    )


def add_scale_slip(parent=None, prefill_data=None):
    """Show the add scale slip form."""
    form = AddScaleSlipForm(
        parent,
        execute_query,
        load_loggers,
        load_contracts,
        load_species,
        load_logtypes,
        load_length,
        load_size,
        get_week_code,
        validate_slip_number,
        validate_numeric_field,
        enter_contract_info,
        CONTRACT_NONE_OPTION,
        prefill_data
    )

def view_paid_out(parent=None):
    """Show the view paid out records window."""
    window = ViewPaidOutWindow(parent, execute_query)

def add_paid_out(parent=None):
    """Show the add paid out form."""
    form = AddPaidOutForm(parent, execute_query, load_loggers, load_weeks)


# ========== MAIN APPLICATION ==========

def main():
    """Initialize and run the main application."""
    root = tk.Tk()
    root.title("Logger Database")
    root.state('zoomed')  # Maximize window
    root.configure(bg="#f5f5f5")
    
    # Main container with padding
    main_container = tk.Frame(root, bg="#f5f5f5")
    main_container.pack(fill="both", expand=True, padx=40, pady=40)
    
    # Header section with gradient-like effect
    header_frame = tk.Frame(main_container, bg="#2c5f2d", height=180)
    header_frame.pack(fill="x", pady=(0, 30))
    header_frame.pack_propagate(False)
    
    # Company logo/title area
    title_container = tk.Frame(header_frame, bg="#2c5f2d")
    title_container.place(relx=0.5, rely=0.5, anchor="center")
    
    tk.Label(title_container, text="🌲", 
             font=("Arial", 48), bg="#2c5f2d", fg="white").pack()
    
    tk.Label(title_container, text="WOODS RUN FOREST PRODUCTS", 
             font=("Arial", 28, "bold"), bg="#2c5f2d", fg="white").pack()
    
    tk.Label(title_container, text="Logger Management System", 
             font=("Arial", 14), bg="#2c5f2d", fg="#B3D9FF").pack(pady=(5, 15))
    
    # Content area
    content_frame = tk.Frame(main_container, bg="#f5f5f5")
    content_frame.pack(fill="both", expand=True)
    
    # Create grid for cards
    content_frame.grid_columnconfigure(0, weight=1)
    content_frame.grid_columnconfigure(1, weight=1)
    content_frame.grid_columnconfigure(2, weight=1)
    
    # Card creation helper with multiple buttons
    def create_card_with_buttons(parent, row, col, title, description, icon, buttons, color):
        """Create a card with multiple action buttons.
        buttons = [(button_text, command), (button_text, command), ...]
        """
        card = tk.Frame(parent, bg="white", relief="raised", borderwidth=1)
        card.grid(row=row, column=col, padx=15, pady=15, sticky="nsew")
        
        # Icon and color bar
        icon_frame = tk.Frame(card, bg=color, height=80)
        icon_frame.pack(fill="x")
        icon_frame.pack_propagate(False)
        
        icon_label = tk.Label(icon_frame, text=icon, font=("Arial", 36), 
                bg=color, fg="white")
        icon_label.pack(expand=True)
        
        # Content area
        content = tk.Frame(card, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        title_label = tk.Label(content, text=title, font=("Arial", 16, "bold"),
                bg="white", fg="#333333")
        title_label.pack(anchor="w")
        
        desc_label = tk.Label(content, text=description, font=("Arial", 10),
                bg="white", fg="#666666", wraplength=250, justify="left")
        desc_label.pack(anchor="w", pady=(5, 15))
        
        # Button container
        button_frame = tk.Frame(content, bg="white")
        button_frame.pack(anchor="w")
        
        # Create multiple buttons
        for btn_text, btn_command in buttons:
            btn = tk.Button(button_frame, text=btn_text, command=btn_command,
                           bg=color, fg="white", font=("Arial", 10, "bold"),
                           relief="flat", cursor="hand2", padx=15, pady=6)
            btn.pack(side="left", padx=(0, 10))
        
        # Hover effect for card
        def on_enter(e):
            card.configure(relief="solid", borderwidth=2)
        def on_leave(e):
            card.configure(relief="raised", borderwidth=1)
        
        card.bind("<Enter>", on_enter)
        card.bind("<Leave>", on_leave)
        
        return card
    
    # Original card creation helper for single button cards
    def create_card(parent, row, col, title, description, icon, command, color, button_text="Open →"):
        card = tk.Frame(parent, bg="white", relief="raised", borderwidth=1)
        card.grid(row=row, column=col, padx=15, pady=15, sticky="nsew")
        
        # Icon and color bar
        icon_frame = tk.Frame(card, bg=color, height=80)
        icon_frame.pack(fill="x")
        icon_frame.pack_propagate(False)
        
        icon_label = tk.Label(icon_frame, text=icon, font=("Arial", 36), 
                bg=color, fg="white")
        icon_label.pack(expand=True)
        
        # Content area
        content = tk.Frame(card, bg="white")
        content.pack(fill="both", expand=True, padx=20, pady=20)
        
        title_label = tk.Label(content, text=title, font=("Arial", 16, "bold"),
                bg="white", fg="#333333")
        title_label.pack(anchor="w")
        
        desc_label = tk.Label(content, text=description, font=("Arial", 10),
                bg="white", fg="#666666", wraplength=250, justify="left")
        desc_label.pack(anchor="w", pady=(5, 15))
        
        # Action button with custom text
        btn = tk.Button(content, text=button_text, command=command,
                       bg=color, fg="white", font=("Arial", 10, "bold"),
                       relief="flat", cursor="hand2", padx=20, pady=8)
        btn.pack(anchor="w")
        
        # Hover effect for card
        def on_enter(e):
            card.configure(relief="solid", borderwidth=2)
        def on_leave(e):
            card.configure(relief="raised", borderwidth=1)
        
        card.bind("<Enter>", on_enter)
        card.bind("<Leave>", on_leave)
        
        # Make card and non-button elements clickable (but NOT the button itself)
        for widget in [card, icon_frame, content, icon_label, title_label, desc_label]:
            widget.bind("<Button-1>", lambda e: command())
            widget.configure(cursor="hand2")
        
        return card
    
    # Dashboard Cards - Row 0
    create_card_with_buttons(content_frame, 0, 0,
                "Scale Slips",
                "Add new scale slip entries or view and manage existing records.",
                "📝",
                [("➕ Add New", lambda: add_scale_slip(root)),
                 ("📋 View All", lambda: view_slip_records(root))],
                "#2c5f2d")

    create_card_with_buttons(content_frame, 0, 1,
                "Loggers",
                "Register new loggers or view and manage logger information.",
                "👤",
                [("➕ Add New", lambda: add_logger(root)),
                 ("👥 View All", lambda: view_loggers(root))],
                "#2c5f2d")

    create_card(content_frame, 0, 2,
                "Reports",
                "Generate detailed reports including cost analysis, weekly logs, and summaries.",
                "📊",
                lambda: reports_db(root),
                "#2c5f2d")

    # Dashboard Cards - Row 1
    create_card_with_buttons(content_frame, 1, 0,
            "Paid Out",
            "Add new payment records or view existing payment history.",
            "💰",
            [("➕ Add New", lambda: add_paid_out(root)),
             ("📋 View All", lambda: view_paid_out(root))],
            "#2c5f2d")

    create_card(content_frame, 1, 1,
                "Search & Export",
                "Advanced search with multiple filters and export results to Excel.",
                "🔍",
                lambda: SearchExportSlipsForm(root, execute_query, load_loggers),
                "#2c5f2d",
                button_text="Search →")

    # Exit card
    create_card(content_frame, 1, 2,
                "Exit Application",
                "Close Logger Management System safely.",
                "🚪",
                root.destroy,
                "#2c5f2d",
                button_text="Close ✕")
    # Make rows expandable
    content_frame.grid_rowconfigure(0, weight=1)
    content_frame.grid_rowconfigure(1, weight=1)
    
    # Footer
    footer_frame = tk.Frame(main_container, bg="#f5f5f5", height=40)
    footer_frame.pack(fill="x", pady=(20, 0))
    
    tk.Label(footer_frame, text="Colfax, WI | 715-962-3608", 
             font=("Arial", 10), bg="#f5f5f5", fg="#666666").pack()
    
    tk.Label(footer_frame, text=f"© {datetime.now().year} Woods Run Forest Products. All rights reserved.", 
             font=("Arial", 9), bg="#f5f5f5", fg="#999999").pack()
    
    root.mainloop()


if __name__ == "__main__":
    main()