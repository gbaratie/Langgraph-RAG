import { useEffect, useState } from 'react';
import Alert from '@mui/material/Alert';
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import TextField from '@mui/material/TextField';
import { clearAdminKey, getAdminKey, setAdminKey } from '@/lib/api';

/**
 * Saisie de la clé d'administration (ADMIN_API_KEY côté serveur).
 * Gardée dans sessionStorage pour l'onglet en cours seulement, jamais dans le build.
 */
export default function AdminKeyField() {
  const [saved, setSaved] = useState(false);
  const [value, setValue] = useState('');

  useEffect(() => {
    setSaved(Boolean(getAdminKey()));
  }, []);

  if (saved) {
    return (
      <Alert
        severity="success"
        sx={{ mb: 2 }}
        action={
          <Button color="inherit" size="small" onClick={() => { clearAdminKey(); setSaved(false); }}>
            Oublier
          </Button>
        }
      >
        Clé d’administration enregistrée pour cet onglet.
      </Alert>
    );
  }

  return (
    <Alert severity="info" sx={{ mb: 2 }}>
      Importer, supprimer ou modifier les réglages demande la clé d’administration.
      <Box
        component="form"
        sx={{ display: 'flex', gap: 1, mt: 1, flexWrap: 'wrap' }}
        onSubmit={(e) => {
          e.preventDefault();
          if (!value.trim()) return;
          setAdminKey(value.trim());
          setValue('');
          setSaved(true);
        }}
      >
        <TextField
          size="small"
          type="password"
          label="Clé d’administration"
          autoComplete="off"
          value={value}
          onChange={(e) => setValue(e.target.value)}
        />
        <Button type="submit" variant="outlined">Enregistrer</Button>
      </Box>
    </Alert>
  );
}
