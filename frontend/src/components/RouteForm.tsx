import { useState } from 'react';
import type { RouteRequest } from '../types';

interface RouteFormProps {
  onSubmit: (request: RouteRequest) => void;
  loading: boolean;
}

export default function RouteForm({ onSubmit, loading }: RouteFormProps) {
  const [origin, setOrigin] = useState('Dallas, TX');
  const [destination, setDestination] = useState('Chicago, IL');
  const [departureDate, setDepartureDate] = useState(() => {
    const now = new Date();
    now.setMinutes(now.getMinutes() + 30);
    const roundedMinutes = Math.ceil(now.getMinutes() / 15) * 15;
    now.setMinutes(roundedMinutes);
    now.setSeconds(0);
    now.setMilliseconds(0);
    
    const year = now.getFullYear();
    const month = String(now.getMonth() + 1).padStart(2, '0');
    const day = String(now.getDate()).padStart(2, '0');
    const hours = String(now.getHours()).padStart(2, '0');
    const minutes = String(now.getMinutes()).padStart(2, '0');
    return `${year}-${month}-${day}T${hours}:${minutes}`;
  });
  const [loadWeight, setLoadWeight] = useState('35000');
  const [checkpointInterval, setCheckpointInterval] = useState('25');
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    const localDate = new Date(departureDate);
    const now = new Date();
    const maxForecast = new Date(now.getTime() + 48 * 60 * 60 * 1000);

    if (localDate < now) {
      setError('Departure time must be in the future');
      return;
    }

    if (localDate > maxForecast) {
      setError('Departure time must be within 48 hours');
      return;
    }

    const request: RouteRequest = {
      origin,
      destination,
      departure_time: localDate.toISOString(),
      load_weight: parseFloat(loadWeight),
      checkpoint_interval: parseFloat(checkpointInterval),
    };

    onSubmit(request);
  };

  return (
    <form className="route-form" onSubmit={handleSubmit}>
      <h2>Route Details</h2>

      {error && (
        <div className="form-error">
          {error}
        </div>
      )}

      <div className="form-group">
        <label htmlFor="origin">Origin</label>
        <input
          type="text"
          id="origin"
          value={origin}
          onChange={(e) => setOrigin(e.target.value)}
          placeholder="e.g., Dallas, TX"
          required
        />
      </div>

      <div className="form-group">
        <label htmlFor="destination">Destination</label>
        <input
          type="text"
          id="destination"
          value={destination}
          onChange={(e) => setDestination(e.target.value)}
          placeholder="e.g., Chicago, IL"
          required
        />
      </div>

      <div className="form-group">
        <label htmlFor="departureDate">Departure Date & Time</label>
        <input
          type="datetime-local"
          id="departureDate"
          value={departureDate}
          onChange={(e) => setDepartureDate(e.target.value)}
          required
        />
      </div>

      <div className="form-group">
        <label htmlFor="loadWeight">Load Weight (lbs)</label>
        <input
          type="number"
          id="loadWeight"
          value={loadWeight}
          onChange={(e) => setLoadWeight(e.target.value)}
          min="0"
          max="80000"
          step="1000"
          required
        />
      </div>

      <div className="form-group">
        <label htmlFor="checkpointInterval">Weather Check Interval (miles)</label>
        <select
          id="checkpointInterval"
          value={checkpointInterval}
          onChange={(e) => setCheckpointInterval(e.target.value)}
        >
          <option value="10">Every 10 miles</option>
          <option value="25">Every 25 miles</option>
          <option value="50">Every 50 miles</option>
        </select>
      </div>

      <button type="submit" className="submit-button" disabled={loading}>
        {loading ? 'Analyzing Routes...' : 'Find Routes'}
      </button>
    </form>
  );
}
