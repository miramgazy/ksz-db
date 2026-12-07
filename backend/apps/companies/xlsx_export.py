"""
Lightweight, zero-dependency OOXML (.xlsx) generator for exporting company lists.
Produces spec-compliant Excel workbooks (ECMA-376) with styled headers,
frozen top row, auto-filter, auto-fitted column widths, and safe XML escaping.
"""
import io
import re
import zipfile
from xml.sax.saxutils import escape

# Strip XML 1.0 illegal control characters (0x00-0x08, 0x0B, 0x0C, 0x0E-0x1F)
_ILLEGAL_XML_RE = re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f]')


def _clean_xml_text(value) -> str:
    if value is None:
        return ''
    text = str(value)
    text = _ILLEGAL_XML_RE.sub('', text)
    return escape(text)


def _col_letter(idx: int) -> str:
    """Converts 1-based column index to Excel column letter (1 -> A, 27 -> AA)."""
    letters = []
    while idx > 0:
        idx, rem = divmod(idx - 1, 26)
        letters.append(chr(65 + rem))
    return ''.join(reversed(letters))


def build_xlsx_bytes(headers: list[str], rows: list[list[tuple[str, int]]], sheet_name: str = 'Заведения') -> bytes:
    """
    Builds an in-memory .xlsx file.

    Args:
        headers: list of header strings
        rows: list of rows, each row is a list of (text_value, style_index) tuples
              Style indices:
                0 = normal data cell
                1 = header cell (blue fill, bold white text)
                2 = ITS highlight cell (soft green fill, bold dark green text)
                3 = inactive status cell (soft rose fill, dark red text)
                4 = active status cell (dark green text)
        sheet_name: Excel worksheet tab name (<= 31 chars)
    """
    safe_sheet_name = _clean_xml_text(sheet_name[:31] or 'Sheet1')
    num_cols = len(headers)
    total_rows = len(rows) + 1
    last_col = _col_letter(num_cols)

    # Calculate column widths from header and data cell lengths
    col_widths = [max(len(str(h)) + 4, 10) for h in headers]
    for row in rows:
        for i, (val, _) in enumerate(row):
            if i < num_cols:
                val_len = len(str(val or ''))
                if val_len + 3 > col_widths[i]:
                    col_widths[i] = min(val_len + 3, 52)

    cols_xml = ''.join(
        f'<col min="{i}" max="{i}" width="{w:.1f}" customWidth="1"/>'
        for i, w in enumerate(col_widths, start=1)
    )

    # Build rows XML
    sheet_rows = []

    # Row 1: Header
    header_cells = []
    for col_idx, h in enumerate(headers, start=1):
        ref = f'{_col_letter(col_idx)}1'
        header_cells.append(
            f'<c r="{ref}" s="1" t="inlineStr"><is><t>{_clean_xml_text(h)}</t></is></c>'
        )
    sheet_rows.append(f'<row r="1" ht="24" customHeight="1">{"".join(header_cells)}</row>')

    # Data rows (Row 2+)
    for row_num, row in enumerate(rows, start=2):
        cells_xml = []
        for col_idx, (val, style_idx) in enumerate(row, start=1):
            ref = f'{_col_letter(col_idx)}{row_num}'
            text = _clean_xml_text(val)
            preserve = ' xml:space="preserve"' if (text.startswith(' ') or text.endswith(' ')) else ''
            cells_xml.append(
                f'<c r="{ref}" s="{style_idx}" t="inlineStr"><is><t{preserve}>{text}</t></is></c>'
            )
        sheet_rows.append(f'<row r="{row_num}" ht="19" customHeight="1">{"".join(cells_xml)}</row>')

    sheet_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        f'<dimension ref="A1:{last_col}{total_rows}"/>'
        '<sheetViews>'
        '<sheetView tabSelected="1" workbookViewId="0">'
        '<pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/>'
        '</sheetView>'
        '</sheetViews>'
        '<sheetFormatPr defaultRowHeight="19"/>'
        f'<cols>{cols_xml}</cols>'
        f'<sheetData>{"".join(sheet_rows)}</sheetData>'
        f'<autoFilter ref="A1:{last_col}{total_rows}"/>'
        '</worksheet>'
    )

    styles_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<fonts count="4">'
        '<font><sz val="10"/><color rgb="FF1E293B"/><name val="Calibri"/></font>'
        '<font><b/><sz val="10"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font>'
        '<font><b/><sz val="10"/><color rgb="FF065F46"/><name val="Calibri"/></font>'
        '<font><sz val="10"/><color rgb="FF9F1239"/><name val="Calibri"/></font>'
        '</fonts>'
        '<fills count="5">'
        '<fill><patternFill patternType="none"/></fill>'
        '<fill><patternFill patternType="gray125"/></fill>'
        '<fill><patternFill patternType="solid"><fgColor rgb="FF1E40AF"/><bgColor indexed="64"/></patternFill></fill>'
        '<fill><patternFill patternType="solid"><fgColor rgb="FFECFDF5"/><bgColor indexed="64"/></patternFill></fill>'
        '<fill><patternFill patternType="solid"><fgColor rgb="FFFFF1F2"/><bgColor indexed="64"/></patternFill></fill>'
        '</fills>'
        '<borders count="2">'
        '<border><left/><right/><top/><bottom/><diagonal/></border>'
        '<border>'
        '<left style="thin"><color rgb="FFE2E8F0"/></left>'
        '<right style="thin"><color rgb="FFE2E8F0"/></right>'
        '<top style="thin"><color rgb="FFE2E8F0"/></top>'
        '<bottom style="thin"><color rgb="FFE2E8F0"/></bottom>'
        '<diagonal/>'
        '</border>'
        '</borders>'
        '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
        '<cellXfs count="5">'
        # 0: Normal data cell
        '<xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" applyFont="1" applyBorder="1" applyAlignment="1">'
        '<alignment vertical="center"/>'
        '</xf>'
        # 1: Header cell
        '<xf numFmtId="0" fontId="1" fillId="2" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1">'
        '<alignment horizontal="left" vertical="center"/>'
        '</xf>'
        # 2: ITS active cell
        '<xf numFmtId="0" fontId="2" fillId="3" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1">'
        '<alignment vertical="center"/>'
        '</xf>'
        # 3: Inactive status cell
        '<xf numFmtId="0" fontId="3" fillId="4" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1">'
        '<alignment vertical="center"/>'
        '</xf>'
        # 4: Active status cell
        '<xf numFmtId="0" fontId="2" fillId="0" borderId="1" xfId="0" applyFont="1" applyBorder="1" applyAlignment="1">'
        '<alignment vertical="center"/>'
        '</xf>'
        '</cellXfs>'
        '</styleSheet>'
    )

    content_types_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
        '</Types>'
    )

    root_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
        '</Relationships>'
    )

    workbook_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        '<sheets>'
        f'<sheet name="{safe_sheet_name}" sheetId="1" r:id="rId1"/>'
        '</sheets>'
        '</workbook>'
    )

    workbook_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
        '</Relationships>'
    )

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr('[Content_Types].xml', content_types_xml)
        zf.writestr('_rels/.rels', root_rels_xml)
        zf.writestr('xl/workbook.xml', workbook_xml)
        zf.writestr('xl/_rels/workbook.xml.rels', workbook_rels_xml)
        zf.writestr('xl/styles.xml', styles_xml)
        zf.writestr('xl/worksheets/sheet1.xml', sheet_xml)

    return buffer.getvalue()
