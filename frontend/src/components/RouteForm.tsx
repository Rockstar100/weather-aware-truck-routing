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
    return now.toISOString().slice(0, 16);
  });
  const [loadWeight, setLoadWeight] = useState('35000');
  const [checkpointInterval, setCheckpointInterval] = useState('25');

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();

    const request: RouteRequest = {
      origin,
      destination,
      departure_time: new Date(departureDate).toISOString(),
      load_weight: parseFloat(loadWeight),
      checkpoint_interval: parseFloat(checkpointInterval),
    };

    onSubmit(request);
  };

  return (
    <form className="route-form" onSubmit={handleSubmit}>
      <h2>Route Details</h2>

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
