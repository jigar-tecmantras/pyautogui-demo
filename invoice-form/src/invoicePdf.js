import { jsPDF } from 'jspdf'

// Sample details: replace these with the real company's.
const COMPANY = {
  name: 'Demo Company Pvt. Ltd.',
  lines: [
    '123, Sample Business Park, Main Road',
    'Your City, State - 000000',
    'Phone: +91 00000 00000  |  Email: billing@example.com',
  ],
}

const BLUE = [29, 78, 216]
const BLACK = [17, 24, 39]
const GRAY = [107, 114, 128]
const LEFT = 15
const RIGHT = 195

const ONES = [
  'Zero', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight',
  'Nine', 'Ten', 'Eleven', 'Twelve', 'Thirteen', 'Fourteen', 'Fifteen',
  'Sixteen', 'Seventeen', 'Eighteen', 'Nineteen',
]
const TENS = [
  '', '', 'Twenty', 'Thirty', 'Forty', 'Fifty', 'Sixty', 'Seventy', 'Eighty',
  'Ninety',
]
const UNITS = [
  [10000000, 'Crore'],
  [100000, 'Lakh'],
  [1000, 'Thousand'],
  [100, 'Hundred'],
]

function numberInWords(n) {
  if (n < 20) return ONES[n]
  if (n < 100) {
    return TENS[Math.floor(n / 10)] + (n % 10 ? ` ${ONES[n % 10]}` : '')
  }
  const [size, name] = UNITS.find(([unit]) => n >= unit)
  const rest = n % size
  return (
    `${numberInWords(Math.floor(n / size))} ${name}` +
    (rest ? ` ${numberInWords(rest)}` : '')
  )
}

export function amountInWords(amount) {
  const totalPaise = Math.round(amount * 100)
  const paise = totalPaise % 100
  return (
    `Rupees ${numberInWords(Math.floor(totalPaise / 100))}` +
    (paise ? ` and ${numberInWords(paise)} Paise` : '') +
    ' Only'
  )
}

function formatMoney(value) {
  return Number(value).toLocaleString('en-IN', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })
}

export function downloadInvoicePdf(form, total) {
  const doc = new jsPDF()

  function write(text, x, y, options = {}) {
    const { size = 10, bold = false, color = BLACK, align = 'left' } = options
    doc.setFont('helvetica', bold ? 'bold' : 'normal')
    doc.setFontSize(size)
    doc.setTextColor(...color)
    doc.text(text, x, y, { align })
  }

  // Splits long text into lines, using the same font it is written in.
  function wrap(text, width, size, bold) {
    doc.setFont('helvetica', bold ? 'bold' : 'normal')
    doc.setFontSize(size)
    return doc.splitTextToSize(text, width)
  }

  // Company header
  write(COMPANY.name, LEFT, 22, { size: 18, bold: true, color: BLUE })
  write(COMPANY.lines, LEFT, 29, { size: 9, color: GRAY })
  write('INVOICE', RIGHT, 22, { size: 22, bold: true, align: 'right' })
  doc.setDrawColor(...BLUE)
  doc.setLineWidth(0.8)
  doc.line(LEFT, 43, RIGHT, 43)

  // Customer and invoice details
  const customer = wrap(form.customer, 95, 12, true)
  write('BILL TO', LEFT, 53, { size: 9, bold: true, color: GRAY })
  write(customer, LEFT, 60, { size: 12, bold: true })
  write('Invoice No:', 130, 53, { color: GRAY })
  write(form.invoice_no, RIGHT, 53, { bold: true, align: 'right' })
  write('Invoice Date:', 130, 60, { color: GRAY })
  write(form.date, RIGHT, 60, { bold: true, align: 'right' })

  // Item table
  let y = 70 + (customer.length - 1) * 5
  doc.setFillColor(...BLUE)
  doc.rect(LEFT, y, RIGHT - LEFT, 9, 'F')
  const head = { bold: true, color: [255, 255, 255] }
  write('No.', 18, y + 6, head)
  write('Item Description', 30, y + 6, head)
  write('Qty', 122, y + 6, { ...head, align: 'right' })
  write('Rate (Rs.)', 157, y + 6, { ...head, align: 'right' })
  write('Amount (Rs.)', 192, y + 6, { ...head, align: 'right' })
  y += 9

  const item = wrap(form.item, 75, 10, false)
  const rowHeight = 10 + (item.length - 1) * 4.5
  write('1', 18, y + 6.5)
  write(item, 30, y + 6.5)
  write(form.qty, 122, y + 6.5, { align: 'right' })
  write(formatMoney(form.rate), 157, y + 6.5, { align: 'right' })
  write(formatMoney(total), 192, y + 6.5, { align: 'right' })
  doc.setDrawColor(209, 213, 219)
  doc.setLineWidth(0.3)
  doc.rect(LEFT, y, RIGHT - LEFT, rowHeight)
  y += rowHeight + 6

  // Total
  doc.setFillColor(239, 246, 255)
  doc.rect(115, y, RIGHT - 115, 11, 'F')
  write('Grand Total', 119, y + 7.2, { size: 12, bold: true })
  write(`Rs. ${formatMoney(total)}`, 192, y + 7.2, {
    size: 12,
    bold: true,
    color: BLUE,
    align: 'right',
  })
  y += 22

  write('Amount in Words', LEFT, y, { size: 9, bold: true, color: GRAY })
  write(wrap(amountInWords(total), RIGHT - LEFT, 10, false), LEFT, y + 6)
  y += 35

  // Signature
  write(`For ${COMPANY.name}`, RIGHT, y, { bold: true, align: 'right' })
  doc.setDrawColor(...GRAY)
  doc.line(140, y + 20, RIGHT, y + 20)
  write('Authorised Signatory', RIGHT, y + 25, {
    size: 9,
    color: GRAY,
    align: 'right',
  })

  // Footer
  doc.setDrawColor(209, 213, 219)
  doc.line(LEFT, 278, RIGHT, 278)
  write('Thank you for your business!', 105, 284, {
    size: 9,
    color: GRAY,
    align: 'center',
  })

  doc.save(`${form.invoice_no}.pdf`)
}
