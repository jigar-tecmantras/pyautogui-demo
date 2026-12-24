import { useRef, useState } from 'react'
import { downloadInvoicePdf } from './invoicePdf'
import './App.css'

// The bot moves through these with Tab, so the order must match invoices.csv.
const FIELDS = [
  { name: 'invoice_no', label: 'Invoice No' },
  { name: 'customer', label: 'Customer' },
  { name: 'date', label: 'Date (DD-MM-YYYY)' },
  { name: 'item', label: 'Item' },
  { name: 'qty', label: 'Qty', type: 'number' },
  { name: 'rate', label: 'Rate (Rs.)', type: 'number' },
]

const EMPTY_FORM = Object.fromEntries(FIELDS.map(({ name }) => [name, '']))

function getTotal({ qty, rate }) {
  return Math.round(Number(qty) * Number(rate) * 100) / 100
}

function App() {
  const [form, setForm] = useState(EMPTY_FORM)
  const firstFieldRef = useRef(null)

  function handleChange(event) {
    const { name, value } = event.target
    setForm((current) => ({ ...current, [name]: value }))
  }

  function handleSubmit(event) {
    event.preventDefault()
    downloadInvoicePdf(form, getTotal(form))
    setForm(EMPTY_FORM)
    firstFieldRef.current.focus()
  }

  return (
    <form className="invoice-form" onSubmit={handleSubmit} autoComplete="off">
      <h1>Invoice Form</h1>

      {FIELDS.map(({ name, label, type = 'text' }, index) => (
        <div className="field" key={name}>
          <label htmlFor={name}>{label}</label>
          <input
            id={name}
            name={name}
            type={type}
            min={type === 'number' ? 0 : undefined}
            step={type === 'number' ? 'any' : undefined}
            value={form[name]}
            onChange={handleChange}
            ref={index === 0 ? firstFieldRef : undefined}
            autoFocus={index === 0}
            autoComplete="off"
            spellCheck={false}
            required
          />
        </div>
      ))}

      <p className="total">
        Total: Rs. <output htmlFor="qty rate">{getTotal(form)}</output>
      </p>

      <button type="submit">Download PDF</button>
    </form>
  )
}

export default App
