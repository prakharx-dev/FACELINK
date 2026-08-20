import { useEffect, useMemo, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { CircleMarker, MapContainer, Marker, Popup, TileLayer, useMap } from 'react-leaflet';
import MarkerClusterGroup from 'react-leaflet-cluster';
import { divIcon, LatLngBounds } from 'leaflet';
import { Card, PageHeader } from '@/components/ui';
import { api } from '@/services/api';
import * as Icons from 'lucide-react';
import 'leaflet/dist/leaflet.css';
import 'react-leaflet-cluster/dist/assets/MarkerCluster.css';
import 'react-leaflet-cluster/dist/assets/MarkerCluster.Default.css';

type LayerName = 'missing_person' | 'sighting' | 'match' | 'camera';
type Feature = {
  type: 'Feature';
  id: string;
  geometry: { type: 'Point'; coordinates: [number, number] };
  properties: Record<string, string | number | boolean | null | undefined>;
};
type FeatureCollection = { type: 'FeatureCollection'; features: Feature[] };

const colors: Record<LayerName, string> = {
  missing_person: '#dc2626',
  sighting: '#d97706',
  match: '#16a34a',
  camera: '#2563eb',
};
const labels: Record<LayerName, string> = {
  missing_person: 'Missing persons',
  sighting: 'Public sightings',
  match: 'Verified matches',
  camera: 'Cameras',
};
const statusOptions = [
  ['active', 'Active'],
  ['under_review', 'Under review'],
  ['found', 'Found'],
  ['closed', 'Closed'],
  ['archived', 'Archived'],
  ['received', 'Received'],
  ['processing', 'Processing'],
  ['processed', 'Processed'],
  ['reviewed', 'Reviewed'],
  ['rejected', 'Rejected'],
  ['confirmed', 'Confirmed'],
] as const;
const indiaBounds: [[number, number], [number, number]] = [
  [8.1, 68.1],
  [35.7, 97.4],
];
const northIndiaFocusBounds: [[number, number], [number, number]] = [
  [23.2, 73.2],
  [34.8, 88.8],
];

function normalized(value: unknown) {
  return String(value ?? '')
    .trim()
    .toLowerCase()
    .replace(/[\s-]+/g, '_');
}

function pointIcon(layer: LayerName) {
  return divIcon({
    className: 'facelink-map-marker',
    html: `<span style="background:${colors[layer]}"></span>`,
    iconSize: [22, 22],
    iconAnchor: [11, 11],
  });
}

function MapController({
  focus,
  reset,
  fit,
}: {
  focus?: Feature;
  reset: number;
  fit: { coordinates: [number, number] }[];
}) {
  const map = useMap();
  useEffect(() => {
    if (focus)
      map.flyTo([focus.geometry.coordinates[1], focus.geometry.coordinates[0]], 14, {
        duration: 0.6,
      });
  }, [focus, map]);
  useEffect(() => {
    if (reset) map.fitBounds(northIndiaFocusBounds, { padding: [24, 24] });
  }, [map, reset]);
  useEffect(() => {
    if (fit.length)
      map.fitBounds(
        new LatLngBounds(fit.map((item) => [item.coordinates[1], item.coordinates[0]])),
        { padding: [30, 30], maxZoom: 14 },
      );
  }, [fit, map]);
  return null;
}

function featureFromCollection(
  collection: FeatureCollection | undefined,
  layer: LayerName,
): Feature[] {
  return (
    collection?.features?.map((feature) => ({
      ...feature,
      properties: { ...feature.properties, layer },
    })) || []
  );
}

export function MapDashboard() {
  const [features, setFeatures] = useState<Feature[]>([]);
  const [mode, setMode] = useState<'markers' | 'heatmap'>('markers');
  const [query, setQuery] = useState('');
  const [status, setStatus] = useState('all');
  const [city, setCity] = useState('all');
  const [state, setState] = useState('all');
  const [confidence, setConfidence] = useState('all');
  const [cameraType, setCameraType] = useState('all');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [visible, setVisible] = useState<Record<LayerName, boolean>>({
    missing_person: true,
    sighting: true,
    match: true,
    camera: true,
  });
  const [focus, setFocus] = useState<Feature>();
  const [reset, setReset] = useState(0);
  const [fitSignal, setFitSignal] = useState(0);
  const [loading, setLoading] = useState(true);
  const mapShell = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let active = true;
    Promise.all([
      api.maps.missingPersons(),
      api.maps.sightings(),
      api.maps.matches(),
      api.maps.cameras(),
    ])
      .then(([missing, sightings, matches, cameras]) => {
        if (active)
          setFeatures([
            ...featureFromCollection(missing, 'missing_person'),
            ...featureFromCollection(sightings, 'sighting'),
            ...featureFromCollection(matches, 'match'),
            ...featureFromCollection(cameras, 'camera'),
          ]);
      })
      .catch(() => active && setFeatures([]))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, []);

  const cities = useMemo(
    () =>
      [
        ...new Set(features.map((item) => String(item.properties.city || '')).filter(Boolean)),
      ].sort(),
    [features],
  );
  const states = useMemo(
    () =>
      [
        ...new Set(features.map((item) => String(item.properties.state || '')).filter(Boolean)),
      ].sort(),
    [features],
  );
  const cameraTypes = useMemo(
    () =>
      [
        ...new Set(
          features.map((item) => String(item.properties.camera_type || '')).filter(Boolean),
        ),
      ].sort(),
    [features],
  );
  const filtered = useMemo(
    () =>
      features.filter((item) => {
        const props = item.properties;
        const layer = props.layer as LayerName;
        const haystack = Object.values(props).map(normalized).join(' ');
        const confidenceOk =
          confidence === 'all' ||
          layer !== 'match' ||
          Number(props.confidence || 0) >= Number(confidence);
        const cameraOk =
          cameraType === 'all' ||
          layer !== 'camera' ||
          normalized(props.camera_type) === normalized(cameraType);
        const date = String(props.date || '').slice(0, 10);
        const dateOk =
          !dateFrom && !dateTo
            ? true
            : !date && layer === 'camera'
              ? true
              : (!dateFrom || date >= dateFrom) && (!dateTo || date <= dateTo);
        return (
          visible[layer] &&
          haystack.includes(normalized(query)) &&
          (status === 'all' || normalized(props.status) === normalized(status)) &&
          (city === 'all' || normalized(props.city) === normalized(city)) &&
          (state === 'all' || normalized(props.state) === normalized(state)) &&
          confidenceOk &&
          cameraOk &&
          dateOk
        );
      }),
    [features, visible, query, status, city, state, confidence, cameraType, dateFrom, dateTo],
  );

  const toggleLayer = (layer: LayerName) =>
    setVisible((current) => ({ ...current, [layer]: !current[layer] }));
  const fullscreen = () => {
    if (mapShell.current && !document.fullscreenElement) mapShell.current.requestFullscreen();
    else if (document.fullscreenElement) document.exitFullscreen();
  };
  useEffect(() => {
    if (query.trim() && filtered[0]) setFocus(filtered[0]);
  }, [query, filtered]);

  return (
    <>
      <PageHeader
        eyebrow="Workspace / Map intelligence"
        title="Map intelligence"
        description="Monitor missing-person cases, public sightings, verified matches, and camera coverage across India."
        action={
          <div className="map-mode-toggle">
            <button
              className={mode === 'markers' ? 'active' : ''}
              onClick={() => setMode('markers')}
            >
              <Icons.MapPinned size={15} /> Markers
            </button>
            <button
              className={mode === 'heatmap' ? 'active' : ''}
              onClick={() => setMode('heatmap')}
            >
              <Icons.Flame size={15} /> Heatmap
            </button>
          </div>
        }
      />
      <div className="map-dashboard">
        <Card className="map-filters">
          <div className="map-search">
            <Icons.Search size={16} />
            <input
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Search case ID, person, city, or state"
            />
          </div>
          <div className="map-filter-grid">
            <label>
              <span>Status</span>
              <select value={status} onChange={(event) => setStatus(event.target.value)}>
                <option value="all">All statuses</option>
                {statusOptions.map(([value, label]) => (
                  <option key={value} value={value}>
                    {label}
                  </option>
                ))}
              </select>
            </label>
            <label>
              <span>City</span>
              <select value={city} onChange={(event) => setCity(event.target.value)}>
                <option value="all">All cities</option>
                {cities.map((item) => (
                  <option key={item}>{item}</option>
                ))}
              </select>
            </label>
            <label>
              <span>Confidence</span>
              <select value={confidence} onChange={(event) => setConfidence(event.target.value)}>
                <option value="all">Any confidence</option>
                <option value="90">90% and above</option>
                <option value="80">80% and above</option>
                <option value="70">70% and above</option>
              </select>
            </label>
            <button
              className="map-reset-filter"
              onClick={() => {
                setQuery('');
                setStatus('all');
                setCity('all');
                setState('all');
                setConfidence('all');
                setCameraType('all');
                setDateFrom('');
                setDateTo('');
              }}
            >
              <Icons.RotateCcw size={15} /> Reset filters
            </button>
          </div>
          <div className="map-layer-list">
            <strong>Layers</strong>
            {(Object.keys(labels) as LayerName[]).map((layer) => (
              <label key={layer}>
                <input
                  type="checkbox"
                  checked={visible[layer]}
                  onChange={() => toggleLayer(layer)}
                />
                <i style={{ background: colors[layer] }} />
                {labels[layer]}
              </label>
            ))}
          </div>
          <div className="map-filter-grid map-filter-grid-secondary">
            <label>
              <span>State</span>
              <select value={state} onChange={(event) => setState(event.target.value)}>
                <option value="all">All states</option>
                {states.map((item) => (
                  <option key={item}>{item}</option>
                ))}
              </select>
            </label>
            <label>
              <span>Camera type</span>
              <select value={cameraType} onChange={(event) => setCameraType(event.target.value)}>
                <option value="all">All cameras</option>
                {cameraTypes.map((item) => (
                  <option key={item} value={item}>
                    {item}
                  </option>
                ))}
              </select>
            </label>
            <label>
              <span>From date</span>
              <input
                type="date"
                value={dateFrom}
                onChange={(event) => setDateFrom(event.target.value)}
              />
            </label>
            <label>
              <span>To date</span>
              <input
                type="date"
                value={dateTo}
                onChange={(event) => setDateTo(event.target.value)}
              />
            </label>
          </div>
        </Card>
        <div className="map-summary">
          <span>
            <strong>{filtered.length}</strong> visible locations
          </span>
          <span>{loading ? 'Loading live data…' : 'Live layer sync active'}</span>
        </div>
        <div className="map-shell" ref={mapShell}>
          <MapContainer
            center={[28.6, 79.2]}
            zoom={6}
            minZoom={4}
            maxZoom={18}
            maxBounds={indiaBounds}
            maxBoundsViscosity={1}
            scrollWheelZoom
            className="map-canvas"
          >
            <TileLayer
              attribution="&copy; OpenStreetMap contributors"
              url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
            />
            <MapController
              focus={focus}
              reset={reset}
              fit={
                fitSignal
                  ? filtered.map((item) => ({ coordinates: item.geometry.coordinates }))
                  : []
              }
            />
            {mode === 'markers' ? (
              <MarkerClusterGroup chunkedLoading>
                {filtered.map((feature) => {
                  const layer = feature.properties.layer as LayerName;
                  return (
                    <Marker
                      key={feature.id}
                      position={[feature.geometry.coordinates[1], feature.geometry.coordinates[0]]}
                      icon={pointIcon(layer)}
                      eventHandlers={{ click: () => setFocus(feature) }}
                    >
                      <Popup>
                        <div className="map-popup">
                          <strong>
                            {String(
                              feature.properties.person_name ||
                                feature.properties.name ||
                                labels[layer],
                            )}
                          </strong>
                          <span>
                            {String(
                              feature.properties.case_id ||
                                feature.properties.sighting_id ||
                                feature.properties.match_id ||
                                feature.properties.id,
                            )}
                          </span>
                          <span>{String(feature.properties.city || 'Location available')}</span>
                          {feature.properties.confidence && (
                            <b>{feature.properties.confidence}% confidence</b>
                          )}
                          {feature.properties.case_id && (
                            <Link to={`/officer/cases/${feature.properties.case_id}`}>
                              View case <Icons.ArrowRight size={13} />
                            </Link>
                          )}
                        </div>
                      </Popup>
                    </Marker>
                  );
                })}
              </MarkerClusterGroup>
            ) : (
              filtered.map((feature) => {
                const layer = feature.properties.layer as LayerName;
                const intensity = layer === 'match' ? 0.72 : layer === 'sighting' ? 0.55 : 0.38;
                return (
                  <CircleMarker
                    key={feature.id}
                    center={[feature.geometry.coordinates[1], feature.geometry.coordinates[0]]}
                    radius={layer === 'sighting' ? 24 : 18}
                    pathOptions={{
                      color: colors[layer],
                      fillColor: colors[layer],
                      fillOpacity: intensity,
                      weight: 1,
                    }}
                  />
                );
              })
            )}
          </MapContainer>
          <div className="map-controls">
            <button onClick={() => setReset((value) => value + 1)} title="Reset view">
              <Icons.Home size={16} />
            </button>
            <button
              onClick={() => {
                setFitSignal((value) => value + 1);
              }}
              title="Fit visible markers"
            >
              <Icons.Maximize2 size={16} />
            </button>
            <button onClick={fullscreen} title="Fullscreen">
              <Icons.Expand size={16} />
            </button>
          </div>
          <div className="map-legend">
            <strong>{mode === 'markers' ? 'Marker view' : 'Activity heatmap'}</strong>
            {(Object.keys(labels) as LayerName[]).map((layer) => (
              <span key={layer}>
                <i style={{ background: colors[layer] }} />
                {labels[layer]}
              </span>
            ))}
          </div>
        </div>
      </div>
    </>
  );
}
