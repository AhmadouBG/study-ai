import styles from './Header.module.css'

const NAV = [
  { key:'accueil',    label:'Accueil',    icon:<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg> },
  { key:'quiz',       label:'Quiz',       icon:<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="12" cy="12" r="10"/><path d="M9.09 9a3 3 0 015.83 1c0 2-3 3-3 3"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg> },
  { key:'flashcards', label:'Flashcards', icon:<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><rect x="2" y="7" width="20" height="14" rx="2"/><path d="M16 7V5a2 2 0 00-2-2h-4a2 2 0 00-2 2v2"/></svg> },
  { key:'stats',      label:'Stats',      icon:<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/></svg> },
]

export default function Header() {
  //const short = sessionId ? sessionId.split('-')[0].toUpperCase() : '...'
  return (
    <header className={styles.header}>
      <div className={styles.logo}>
        <div className={styles.logoIcon}>📖</div>
        <span className={styles.logoText}>StudyAI</span>
      </div>
      <nav className={styles.nav}>
        {NAV.map(n => (
          <button key={n.key}
            className={`${styles.navBtn} `}
            >
            {n.icon}{n.label}
          </button>
        ))}
      </nav>
      <div className={styles.userBadge}>
        <div className={styles.userAvatar}>U</div>
        {/* <span>{short}</span> */}
      </div>
    </header>
  )
}
