"use client";

import { Mic, Phone, PhoneOff, Volume2 } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import styles from "./call-panel.module.css";
import type { VoicePhase } from "./voice-conversation";

type CallPanelProps = {
  phase: VoicePhase;
  status: string;
  connectedAt?: number;
  notice: string;
  onEnd: () => void;
};

function CallDuration({ connectedAt }: { connectedAt?: number }) {
  const [seconds, setSeconds] = useState(0);

  useEffect(() => {
    if (connectedAt === undefined) return;
    const timer = window.setInterval(() => {
      setSeconds(Math.floor((performance.now() - connectedAt) / 1_000));
    }, 1_000);
    return () => window.clearInterval(timer);
  }, [connectedAt]);

  const minutes = String(Math.floor(seconds / 60)).padStart(2, "0");
  const remainder = String(seconds % 60).padStart(2, "0");
  return <span className={styles.duration}>{minutes}:{remainder}</span>;
}

export function CallPanel({ phase, status, connectedAt, notice, onEnd }: CallPanelProps) {
  const endButton = useRef<HTMLButtonElement>(null);
  useEffect(() => { endButton.current?.focus({ preventScroll: true }); }, []);

  return (
    <section className={styles.panel} aria-labelledby="call-title" data-phase={phase}>
      <div className={styles.top}>
        <div className={styles.title}>
          <Phone size={16} aria-hidden="true" />
          <h3 id="call-title">Ovozli qo‘ng‘iroq</h3>
        </div>
        <CallDuration connectedAt={connectedAt} />
      </div>
      <div className={styles.activity} role="status" aria-atomic="true">
        <span className={styles.indicator} aria-hidden="true">
          {phase === "listening" ? <Mic size={19} /> : phase === "speaking" ? <Volume2 size={19} /> : <Phone size={18} />}
        </span>
        <div>
          <p className={styles.status}>{status}</p>
          {notice && <p className={styles.notice}>{notice}</p>}
        </div>
      </div>
      <button type="button" className={styles.end} ref={endButton} onClick={onEnd}>
        <PhoneOff size={17} aria-hidden="true" />
        Qo‘ng‘iroqni tugatish
      </button>
    </section>
  );
}
