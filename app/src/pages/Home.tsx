import styles from './Home.module.css'

const MATIERES=['Physique','Chimie','Biologie','Mathématiques','Histoire','Géographie','Informatique','Langues','Droit']
// const STEPS={queued:'En attente…',preprocessing:'🖼️ Prétraitement…',ocr:'👁️ Extraction OCR…',cleaning:'🧹 Nettoyage…',detecting:'🔍 Détection…',structuring:'🧠 Structuration…',generating:'⚡ Génération…',done:'✅ Terminé !'}

// function fmt(n){return n<1024?`${n}o`:n<1048576?`${(n/1024).toFixed(1)}Ko`:`${(n/1048576).toFixed(1)}Mo`}

export default function Home() {
//   const [file,setFile]=useState(null)
//   const [drag,setDrag]=useState(false)
//   const [mat,setMat]=useState('Physique')
//   const ref=useRef()
//   const {generate,loading,progress,result,error,reset}=useGenerate()

//   if(result&&!loading){onResult(result);return null}

//   function pick(f){if(!f)return;setFile(f);reset()}
//   function onDrop(e){e.preventDefault();setDrag(false);pick(e.dataTransfer.files[0])}

  return (
    <div className={styles.page}>
      {/* Banner */}
      <div className={styles.banner}>
        <div className={styles.bannerTitle}>Bienvenue <span>👋</span></div>
        <div className={styles.bannerId}>ID utilisateur : <strong> dad </strong></div>
        <div className={styles.bannerSub}>Tu as parcouru <strong>45%</strong> de ton programme ce trimestre.</div>
        <div className={styles.progressRow}><span>Progression globale</span><span>45%</span></div>
        <div className={styles.progressTrack}><div className={styles.progressFill} style={{width:'45%'}}/></div>
      </div>

      {/* Import */}
      <div className={styles.sectionHeader}>
        <div className={styles.sectionTitle}>
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
          Importer un cours
        </div>
        <select className={styles.select}>
          {MATIERES.map(m=><option key={m}>{m}</option>)}
        </select>
      </div>
{/* 
      {!file?(
        <div className={`${styles.uploadZone}${drag?' '+styles.dragover:''}`}
          onClick={()=>ref.current.click()}
          onDragOver={e=>{e.preventDefault();setDrag(true)}}
          onDragLeave={()=>setDrag(false)}
          onDrop={onDrop}>
          <div className={styles.uploadIconWrap}>
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
          </div>
          <div className={styles.uploadTitle}>Glissez vos fichiers ici ou cliquez</div>
          <div className={styles.uploadSub}>JPG, PNG, PDF — max 20 Mo</div>
          <input ref={ref} type="file" accept="image/*" hidden onChange={e=>pick(e.target.files[0])}/>
        </div>
      ):( */}
        <div className={styles.preview}>
          <div className={styles.previewBar}>
            <span className={styles.previewName}>📄 {}</span>
            <span className={styles.previewSize}>{}</span>
            <button className={styles.removeBtn}>🗑️ Supprimer</button>
          </div>
        </div>
      {/* )} */}

      {/* {loading&&progress&&(
        <div className={styles.progressBox}>
          <div className={styles.progressBarWrap}><div className={styles.progressBarFill} style={{width:`${progress.pct}%`}}/></div>
          <div className={styles.progressLabel}>{STEPS[progress.step]||progress.detail}</div>
        </div>
      )} */}
      {/* {error&&<div className={styles.errorBox}>❌ {error}</div>}

      <div className={styles.analyseRow}>
        <button className={styles.analyseBtn}>
          {loading?'Analyse en cours…':'Analyser'}
        </button>
      </div> */}

      {/* Derniers cours */}
      <div style={{marginTop:32}}>
        <div className={styles.recentTitle}>
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 11-.49-6.49"/></svg>
          Derniers cours traités
        </div>
        {!history?.length?(
          <div className={styles.recentEmpty}>Aucun cours analysé pour l'instant.</div>
        ):(
          <div className={styles.recentList}>
            {/* {history.slice(0,5).map((r,i)=>(
              <div key={i} className={styles.recentItem}>
                <div>
                  <div className={styles.recentName}>{r.title??'Sans titre'}</div>
                  <div className={styles.recentMeta}>{r.flashcards?.length??0} flashcards · {r.quiz?.length??0} questions</div>
                </div>
                <span className={styles.recentTag}>{r.note_type??'général'}</span>
              </div>
            ))} */}
          </div>
        )}
      </div>

      <div className={styles.footer}>© 2024 StudyAI — Propulsé par LLM Local &amp; EasyOCR</div>
    </div>
  )
}
