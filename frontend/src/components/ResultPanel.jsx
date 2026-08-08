import { categoryMeta } from '../categories'

export default function ResultPanel({ result }) {
  const { predicted_class, confidence, probabilities } = result
  const top = categoryMeta(predicted_class)

  const ranked = Object.entries(probabilities).sort((a, b) => b[1] - a[1])

  return (
    <div className="ticket" style={{ '--bin-color': top.color }}>
      <div className="ticket__header">
        <span className="ticket__eyebrow">SORT RESULT</span>
        <span className="ticket__code">#{top.code}</span>
      </div>

      <div className="ticket__main">
        <div className="ticket__swatch" aria-hidden="true" />
        <div>
          <div className="ticket__label">{top.label}</div>
          <div className="ticket__note">{top.note}</div>
        </div>
      </div>

      <div className="ticket__confidence">
        <div className="ticket__confidence-row">
          <span>CONFIDENCE</span>
          <span>{Math.round(confidence * 100)}%</span>
        </div>
        <div className="gauge">
          <div className="gauge__fill" style={{ width: `${confidence * 100}%` }} />
        </div>
      </div>

      <div className="ticket__breakdown">
        {ranked.map(([name, value]) => {
          const meta = categoryMeta(name)
          return (
            <div className="readout-row" key={name}>
              <span className="readout-row__label">{meta.label}</span>
              <div className="readout-row__track">
                <div
                  className="readout-row__fill"
                  style={{ width: `${value * 100}%`, background: meta.color }}
                />
              </div>
              <span className="readout-row__value">{(value * 100).toFixed(1)}%</span>
            </div>
          )
        })}
      </div>
    </div>
  )
}
