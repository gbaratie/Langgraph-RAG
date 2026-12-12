import { useCallback, useEffect, useRef, useState } from 'react';
import Alert from '@mui/material/Alert';
import Button from '@mui/material/Button';
import CircularProgress from '@mui/material/CircularProgress';
import Snackbar from '@mui/material/Snackbar';
import { healthCheck } from '@/lib/api';

/** Au-delà de ce délai, on suppose que l'API (Render gratuit) sort de veille. */
const SLOW_AFTER_MS = 2500;
/** Une sortie de veille prend jusqu'à une minute environ (plus si le modèle se charge). */
const GIVE_UP_AFTER_MS = 120 * 1000;
const RETRY_EVERY_MS = 5000;

type Status = 'ok' | 'waking' | 'down';

/**
 * Affiche « serveur en cours de démarrage » quand l'API tarde à répondre,
 * au lieu de laisser croire que le site est cassé.
 */
export default function ServerWakeNotice() {
  const [status, setStatus] = useState<Status>('ok');
  const attempt = useRef(0);

  const wake = useCallback(async () => {
    const current = ++attempt.current;
    const startedAt = Date.now();
    const slowTimer = setTimeout(() => {
      if (attempt.current === current) setStatus('waking');
    }, SLOW_AFTER_MS);

    while (attempt.current === current) {
      try {
        await healthCheck();
        clearTimeout(slowTimer);
        setStatus('ok');
        return;
      } catch {
        // Pas encore prêt : on réessaie.
      }
      if (Date.now() - startedAt > GIVE_UP_AFTER_MS) {
        clearTimeout(slowTimer);
        setStatus('down');
        return;
      }
      await new Promise((resolve) => setTimeout(resolve, RETRY_EVERY_MS));
    }
    clearTimeout(slowTimer);
  }, []);

  useEffect(() => {
    void wake();
    return () => {
      attempt.current += 1;
    };
  }, [wake]);

  return (
    <Snackbar open={status !== 'ok'} anchorOrigin={{ vertical: 'bottom', horizontal: 'center' }}>
      {status === 'waking' ? (
        <Alert severity="info" icon={<CircularProgress size={18} />} role="status">
          Le serveur démarre, cela peut prendre jusqu’à une minute…
        </Alert>
      ) : (
        <Alert
          severity="error"
          action={
            <Button color="inherit" size="small" onClick={() => void wake()}>
              Réessayer
            </Button>
          }
        >
          Le serveur ne répond pas.
        </Alert>
      )}
    </Snackbar>
  );
}
