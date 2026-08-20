import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import * as Icons from 'lucide-react';
import { Avatar, Badge, Button, Card, EmptyState, PageHeader, UploadZone } from '@/components/ui';
import { CaseTable, FormSection, Timeline } from '@/components/layouts';
import type { Case } from '@/data/types';
import { api } from '@/services/api';

export function Dashboard() {
  const [recentCases, setRecentCases] = useState<Case[]>([]);
  const [metrics, setMetrics] = useState({
    activeCases: 0,
    sightings: 0,
    matches: 0,
    cities: 0,
  });
  const [statusCounts, setStatusCounts] = useState<Record<string, number>>({});
  const [liveData, setLiveData] = useState(false);

  useEffect(() => {
    Promise.allSettled([api.analytics.dashboard(), api.cases.list({ page_size: 4 })]).then(
      ([analyticsResult, casesResult]) => {
        if (analyticsResult.status === 'fulfilled') {
          const data = analyticsResult.value as {
            active_cases?: number;
            sightings_total?: number;
            matches_total?: number;
            top_cities?: unknown[];
            case_statuses?: { _id?: string; count?: number }[];
          };
          setMetrics(() => ({
            activeCases: data.active_cases ?? 0,
            sightings: data.sightings_total ?? 0,
            matches: data.matches_total ?? 0,
            cities: data.top_cities?.length ?? 0,
          }));
          if (data.case_statuses?.length)
            setStatusCounts(
              Object.fromEntries(
                data.case_statuses.map((item) => [
                  String(item._id || 'Other').replaceAll('_', ' '),
                  item.count || 0,
                ]),
              ),
            );
          setLiveData(true);
        }
        if (casesResult.status === 'fulfilled') setRecentCases(casesResult.value.items);
      },
    );
  }, []);

  const maxStatusCount = Math.max(...Object.values(statusCounts), 1);
  return (
    <div className="dashboard-page">
      <PageHeader
        eyebrow={`${new Intl.DateTimeFormat('en-IN', { dateStyle: 'full' }).format(new Date())} · India operations`}
        title="Officer command centre"
        description="Review active cases, public reports, and AI-assisted matches from one workspace."
        action={
          <Button icon={Icons.Plus}>
            <Link to="/officer/register">Register missing person</Link>
          </Button>
        }
      />
      <div className="stat-grid">
        {[
          [String(metrics.activeCases), 'Active cases'],
          [String(metrics.sightings), 'Public sightings'],
          [String(metrics.matches), 'AI matches'],
          [String(metrics.cities), 'Cities with reports'],
        ].map(([value, label]) => (
          <Card key={label}>
            <span className="stat-label">{label}</span>
            <strong className="stat-value">{value}</strong>
            <span className="stat-foot">
              {liveData ? 'Synced from FaceLink API' : 'Waiting for API data'}
            </span>
          </Card>
        ))}
      </div>
      <div className="dashboard-grid">
        <Card className="wide-card">
          <div className="card-heading">
            <div>
              <h2>Case status overview</h2>
              <p>Current workload across registered missing-person cases</p>
            </div>
          </div>
          {Object.keys(statusCounts).length ? (
            <div className="dashboard-status-list">
              {Object.entries(statusCounts).map(([label, count]) => (
                <div key={label}>
                  <div>
                    <strong>{label}</strong>
                    <span>
                      {count} case{count === 1 ? '' : 's'}
                    </span>
                  </div>
                  <i>
                    <b style={{ width: `${(count / maxStatusCount) * 100}%` }} />
                  </i>
                </div>
              ))}
            </div>
          ) : (
            <EmptyState
              title="No case status data"
              text="Register a missing person to populate this overview."
            />
          )}
          <div className="dashboard-trust-note">
            <Icons.ShieldCheck size={16} />
            <span>AI suggestions support investigations; officers make every final decision.</span>
          </div>
        </Card>
        <Card>
          <div className="card-heading">
            <div>
              <h2>Next actions</h2>
              <p>Operational shortcuts for today</p>
            </div>
          </div>
          <div className="quick-actions">
            <Link to="/officer/register">
              <Icons.Plus size={18} /> Register a missing person <Icons.ArrowRight size={15} />
            </Link>
            <Link to="/officer/cctv">
              <Icons.Upload size={18} /> Upload CCTV footage <Icons.ArrowRight size={15} />
            </Link>
            <Link to="/officer/map">
              <Icons.MapPinned size={18} /> Open India map intelligence{' '}
              <Icons.ArrowRight size={15} />
            </Link>
            <Link to="/officer/surveillance">
              <Icons.Radio size={18} /> Review surveillance <Icons.ArrowRight size={15} />
            </Link>
          </div>
        </Card>
      </div>
      <Card>
        <div className="card-heading">
          <div>
            <h2>Recent cases</h2>
            <p>Latest cases available to your officer workspace</p>
          </div>
          <Link className="text-link" to="/officer/cases">
            View all <Icons.ArrowRight size={15} />
          </Link>
        </div>
        {recentCases.length ? (
          <CaseTable rows={recentCases} />
        ) : (
          <EmptyState
            title="No cases registered"
            text="Cases created through the registration workflow will appear here."
          />
        )}
      </Card>
    </div>
  );
}

export function CasesPage() {
  const [query, setQuery] = useState('');
  const [rows, setRows] = useState<Case[]>([]);
  useEffect(() => {
    api.cases
      .list()
      .then((response) => response.items.length && setRows(response.items))
      .catch(() => undefined);
  }, []);
  const filtered = useMemo(
    () =>
      rows.filter((item) =>
        `${item.name} ${item.id} ${item.city}`.toLowerCase().includes(query.toLowerCase()),
      ),
    [query, rows],
  );
  return (
    <>
      <PageHeader
        eyebrow="Workspace / Cases"
        title="Cases"
        description="Manage and monitor all missing person cases."
        action={
          <Button icon={Icons.Plus}>
            <Link to="/officer/register">Register missing person</Link>
          </Button>
        }
      />
      <Card>
        <div className="toolbar">
          <div className="search-field">
            <Icons.Search size={16} />
            <input
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Search cases by name, ID, or location"
            />
          </div>
          <button className="filter-button">
            <Icons.Filter size={16} /> Filters
          </button>
        </div>
        {filtered.length ? (
          <CaseTable rows={filtered} />
        ) : (
          <EmptyState title="No cases found" text="Try adjusting your search." />
        )}
      </Card>
    </>
  );
}

export function CaseDetails() {
  const { id = '' } = useParams();
  const [item, setItem] = useState<Case | null>(null);
  useEffect(() => {
    if (id)
      api.cases
        .get(id)
        .then(setItem)
        .catch(() => setItem(null));
  }, [id]);
  if (!item)
    return (
      <EmptyState
        title="Case not found"
        text="This case is not available in the connected database."
      />
    );
  const ageSummary = item.age ? `${item.age} years` : 'Age not recorded';
  const timeline = [
    {
      timestamp: `Last updated ${item.updated}`,
      title: 'Case record updated',
      description: `Current status: ${item.status}.`,
      tone: 'teal' as const,
    },
    {
      timestamp: `Last seen ${item.lastSeen}`,
      title: 'Last known location recorded',
      description: item.city,
      tone: 'blue' as const,
    },
  ];
  return (
    <>
      <Link className="back-link" to="/officer/cases">
        <Icons.ArrowLeft size={15} /> Back to cases
      </Link>
      <PageHeader
        eyebrow={`Case ${item.id}`}
        title={item.name}
        description={`${ageSummary} · Last seen ${item.lastSeen} in ${item.city}`}
        action={
          <Button icon={Icons.Sparkles}>
            <Link to="/officer/matches">View AI matches</Link>
          </Button>
        }
      />
      <div className="detail-grid">
        <Card className="profile-card">
          <div className="profile-head">
            <Avatar src={item.image} name={item.name} size="lg" />
            <div>
              <Badge>{item.status}</Badge>
              <h2>{item.name}</h2>
              <p>
                {item.id} · Last updated {item.updated}
              </p>
            </div>
          </div>
          <h3>About this person</h3>
          <p className="body-copy">
            This case is currently {item.status.toLowerCase()}. The last known location is recorded
            as {item.city}.
          </p>
        </Card>
        <Card>
          <div className="card-heading">
            <div>
              <h2>Case timeline</h2>
              <p>Activity and updates</p>
            </div>
          </div>
          <Timeline entries={timeline} />
        </Card>
      </div>
      <Card>
        <div className="card-heading">
          <div>
            <h2>Reference images</h2>
            <p>Submitted by the guardian</p>
          </div>
        </div>
        {item.referenceImages.length ? (
          <div className="reference-image-grid">
            {item.referenceImages.map((source, index) => (
              <a
                className="reference-image"
                href={source}
                target="_blank"
                rel="noreferrer"
                key={`${source}-${index}`}
              >
                <img src={source} alt={`${item.name} reference photograph ${index + 1}`} />
                <span>Reference {index + 1}</span>
              </a>
            ))}
          </div>
        ) : (
          <EmptyState
            title="No reference images found"
            text="This case has no reference photographs attached yet."
          />
        )}
      </Card>
    </>
  );
}

type ApiMatch = {
  match_id: string;
  case_id: string;
  sighting_id?: string;
  confidence?: number;
  similarity_score?: number;
  verification_status?: string;
  location?: { city?: string; address?: string };
  created_at?: string;
};

type ApiSighting = {
  media?: Array<{ secure_url?: string; path?: string }>;
};

function matchScore(match: ApiMatch) {
  const score = Number(match.confidence ?? match.similarity_score ?? 0);
  return score <= 1 ? Math.round(score * 100) : Math.round(score);
}

function matchLocation(match: ApiMatch) {
  return match.location?.city || match.location?.address || match.sighting_id || 'Linked sighting';
}

export function MatchesPage() {
  const [query, setQuery] = useState('');
  const [items, setItems] = useState<ApiMatch[]>([]);
  const [caseNames, setCaseNames] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([api.matches.list(), api.cases.list({ page_size: 100 })])
      .then(([matchesResponse, casesResponse]) => {
        setItems(matchesResponse.items || []);
        setCaseNames(Object.fromEntries(casesResponse.items.map((item) => [item.id, item.name])));
      })
      .catch(() => setItems([]))
      .finally(() => setLoading(false));
  }, []);

  const filtered = items.filter((match) =>
    `${caseNames[match.case_id] || match.case_id} ${matchLocation(match)} ${match.verification_status || ''}`
      .toLowerCase()
      .includes(query.toLowerCase()),
  );

  return (
    <>
      <PageHeader
        eyebrow="Workspace / AI matches"
        title="AI matches"
        description="Review potential matches surfaced by the connected FaceLink services."
      />
      <Card>
        <div className="toolbar">
          <div className="search-field">
            <Icons.Search size={16} />
            <input
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Search cases, sightings, or status"
            />
          </div>
        </div>
        {filtered.length ? (
          <div className="match-list">
            {filtered.map((match) => {
              const person = caseNames[match.case_id] || match.case_id;
              return (
                <Link
                  className="match-row"
                  to={`/officer/matches/${match.match_id}`}
                  key={match.match_id}
                >
                  <Avatar name={person} />
                  <span>
                    <strong>{person}</strong>
                    <small>
                      {matchLocation(match)} · {match.verification_status || 'pending review'}
                    </small>
                  </span>
                  <b>{matchScore(match)}%</b>
                </Link>
              );
            })}
          </div>
        ) : (
          <EmptyState
            title={loading ? 'Loading AI matches' : 'No AI matches available'}
            text={
              loading
                ? 'Fetching connected match records.'
                : 'New AI match records will appear here.'
            }
          />
        )}
      </Card>
    </>
  );
}

export function MatchDetails() {
  const { id = '' } = useParams();
  const [match, setMatch] = useState<ApiMatch | null>(null);
  const [caseItem, setCaseItem] = useState<Case | null>(null);
  const [sighting, setSighting] = useState<ApiSighting | null>(null);
  const [decisionError, setDecisionError] = useState('');

  useEffect(() => {
    if (!id) return;
    api.matches
      .get(id)
      .then(async (result: ApiMatch) => {
        setMatch(result);
        const [caseResult, sightingResult] = await Promise.allSettled([
          api.cases.get(result.case_id),
          result.sighting_id ? api.sightings.get(result.sighting_id) : Promise.resolve(null),
        ]);
        if (caseResult.status === 'fulfilled') setCaseItem(caseResult.value);
        if (sightingResult.status === 'fulfilled')
          setSighting(sightingResult.value as ApiSighting | null);
      })
      .catch(() => setMatch(null));
  }, [id]);

  const decide = async (decision: 'confirm' | 'reject') => {
    if (!match) return;
    setDecisionError('');
    try {
      const updated = await api.matches.decide(match.match_id, decision);
      setMatch(updated);
    } catch {
      setDecisionError('Unable to save the officer decision. Please try again.');
    }
  };

  if (!match)
    return (
      <EmptyState
        title="Match not found"
        text="This AI match is not available in the connected database."
      />
    );

  const person = caseItem?.name || match.case_id;
  const sightingImage = sighting?.media?.[0]?.secure_url || sighting?.media?.[0]?.path || '';
  return (
    <>
      <Link className="back-link" to="/officer/matches">
        <Icons.ArrowLeft size={15} /> Back to matches
      </Link>
      <PageHeader
        eyebrow={`Match ${match.match_id}`}
        title={person}
        description={`${matchScore(match)}% similarity · ${match.verification_status || 'pending officer review'}`}
        action={
          <>
            <Button variant="secondary" onClick={() => void decide('reject')}>
              Reject
            </Button>
            <Button icon={Icons.Check} onClick={() => void decide('confirm')}>
              Confirm match
            </Button>
          </>
        }
      />
      {decisionError && <p className="error camera-error">{decisionError}</p>}
      <div className="comparison-grid">
        <Card>
          <h2>Registered reference</h2>
          {caseItem?.image ? (
            <img className="comparison-image" src={caseItem.image} alt={`${person} reference`} />
          ) : (
            <EmptyState
              title="No reference image"
              text="The connected case has no viewable reference photo."
            />
          )}
        </Card>
        <Card>
          <h2>Reported sighting</h2>
          {sightingImage ? (
            <img className="comparison-image" src={sightingImage} alt="Reported sighting" />
          ) : (
            <EmptyState
              title="No sighting image"
              text="The connected match has no viewable sighting media."
            />
          )}
        </Card>
      </div>
    </>
  );
}

export function RegisterPage() {
  const [step, setStep] = useState(1);
  const [submitted, setSubmitted] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [caseId, setCaseId] = useState('');
  const [form, setForm] = useState({
    firstName: '',
    lastName: '',
    dateOfBirth: '',
    gender: '',
    guardianName: '',
    guardianPhone: '',
    address: '',
    city: 'New Delhi',
    state: 'Delhi',
    lastSeenAt: '',
    description: '',
    identifyingFeatures: '',
  });
  const [referenceFiles, setReferenceFiles] = useState<File[]>([]);

  const update = (key: keyof typeof form, value: string) =>
    setForm((current) => ({ ...current, [key]: value }));

  const validateStep = () => {
    setError('');
    if (
      step === 1 &&
      (!form.firstName.trim() || !form.lastName.trim() || !form.guardianName.trim())
    ) {
      setError('Enter the person’s first name, last name, and guardian name.');
      return false;
    }
    if (step === 2 && (!form.address.trim() || !form.city.trim() || !form.description.trim())) {
      setError('Enter the last-seen location and a useful description.');
      return false;
    }
    if (step === 3 && referenceFiles.length === 0) {
      setError('Add at least one clear reference photograph.');
      return false;
    }
    return true;
  };

  const createCase = async () => {
    if (!validateStep()) return;
    setSaving(true);
    setError('');
    try {
      const payload = {
        person: {
          first_name: form.firstName.trim(),
          last_name: form.lastName.trim(),
          date_of_birth: form.dateOfBirth ? new Date(form.dateOfBirth).toISOString() : undefined,
          gender: form.gender || undefined,
          identifying_features: form.identifyingFeatures.trim() || undefined,
        },
        guardian: {
          name: form.guardianName.trim(),
          relationship: 'guardian',
          phone: form.guardianPhone.trim() || undefined,
        },
        last_seen: {
          at: form.lastSeenAt ? new Date(form.lastSeenAt).toISOString() : new Date().toISOString(),
          description: form.description.trim(),
          location: {
            type: 'Point',
            address: form.address.trim(),
            city: form.city.trim(),
            state: form.state.trim() || undefined,
            country: 'India',
          },
        },
      };
      const multipart = new FormData();
      multipart.append('payload', JSON.stringify(payload));
      referenceFiles.forEach((file) => multipart.append('images', file));
      const created = await api.cases.createWithImages(multipart);
      setCaseId(created.case_id || '');
      setSubmitted(true);
    } catch (requestError: any) {
      const detail = requestError?.response?.data?.detail;
      const validationDetail = Array.isArray(detail)
        ? detail.map((item: { msg?: string }) => item.msg || 'Invalid registration field').join(' ')
        : '';
      setError(
        typeof detail === 'string'
          ? detail
          : validationDetail
            ? validationDetail
            : 'The case could not be registered. Check the officer session and try again.',
      );
    } finally {
      setSaving(false);
    }
  };

  if (submitted)
    return (
      <Card>
        <div className="success-page">
          <div className="success-icon">
            <Icons.Check size={28} />
          </div>
          <p className="eyebrow">Case created {caseId ? `· ${caseId}` : ''}</p>
          <h2>Registration submitted successfully.</h2>
          <p>Reference photographs have been stored for AI indexing and officer verification.</p>
          <Link to="/officer/cases" className="btn btn-primary">
            View cases
          </Link>
        </div>
      </Card>
    );

  const textField = (label: string, key: keyof typeof form, type = 'text', placeholder = '') => (
    <label className="field">
      <span>{label}</span>
      <input
        type={type}
        value={form[key]}
        placeholder={placeholder}
        onChange={(event) => update(key, event.target.value)}
      />
    </label>
  );

  return (
    <>
      <PageHeader
        eyebrow="Workspace / New case"
        title="Register missing person"
        description="Create a searchable case with verified details and reference photographs."
      />
      <Card className="register-card">
        <div className="form-stepper">
          {['Personal details', 'Last seen', 'Reference images', 'Review'].map((label, index) => (
            <div className={step > index ? 'done' : ''} key={label}>
              <span>{index + 1}</span>
              <strong>{label}</strong>
            </div>
          ))}
        </div>
        {step === 1 && (
          <FormSection
            title="Personal details"
            description="Enter the details used to identify and contact the right family or guardian."
          >
            <div className="upload-fields">
              {textField('First name', 'firstName', 'text', 'e.g. Aarav')}
              {textField('Last name', 'lastName', 'text', 'e.g. Sharma')}
              <label className="field date-field">
                <span>Date of birth</span>
                <input
                  className="date-input"
                  type="date"
                  value={form.dateOfBirth}
                  max={new Date().toISOString().slice(0, 10)}
                  onChange={(event) => update('dateOfBirth', event.target.value)}
                />
              </label>
              <fieldset className="field gender-field">
                <legend>Gender</legend>
                <div className="gender-options">
                  {[
                    ['female', 'Female'],
                    ['male', 'Male'],
                    ['other', 'Other'],
                  ].map(([value, label]) => (
                    <label
                      className={`gender-option ${form.gender === value ? 'selected' : ''}`}
                      key={value}
                    >
                      <input
                        type="radio"
                        name="gender"
                        value={value}
                        checked={form.gender === value}
                        onChange={(event) => update('gender', event.target.value)}
                      />
                      <span>{label}</span>
                    </label>
                  ))}
                </div>
              </fieldset>
            </div>
            <div className="upload-fields">
              {textField('Guardian name', 'guardianName', 'text', 'Parent or complainant name')}
              {textField('Guardian phone', 'guardianPhone', 'tel', '+91')}
            </div>
            {textField(
              'Identifying features',
              'identifyingFeatures',
              'text',
              'Scars, tattoos, glasses, or other details',
            )}
          </FormSection>
        )}
        {step === 2 && (
          <FormSection
            title="Last seen details"
            description="Capture the most useful starting point for the investigation."
          >
            {textField(
              'Last-seen address or landmark',
              'address',
              'text',
              'Street, landmark, police station, or area',
            )}
            <div className="upload-fields">
              {textField('City', 'city', 'text', 'New Delhi')}
              {textField('State', 'state', 'text', 'Delhi')}
              {textField('Last seen date and time', 'lastSeenAt', 'datetime-local')}
            </div>
            {textField(
              'What happened / clothing and appearance',
              'description',
              'text',
              'Describe when and where the person was last seen',
            )}
          </FormSection>
        )}
        {step === 3 && (
          <FormSection
            title="Reference images"
            description="Add clear photographs with a visible face. These are used to create the AI face signature."
          >
            <label className="upload-zone has-file">
              <input
                type="file"
                accept="image/jpeg,image/png,image/webp"
                multiple
                onChange={(event) =>
                  setReferenceFiles(Array.from(event.target.files || []).slice(0, 5))
                }
              />
              <span className="upload-icon">
                <Icons.FileImage size={24} />
              </span>
              <strong>
                {referenceFiles.length
                  ? `${referenceFiles.length} photo${referenceFiles.length > 1 ? 's' : ''} selected`
                  : 'Choose reference photographs'}
              </strong>
              <span>JPG, PNG, or WebP · up to 5 photos</span>
            </label>
            {referenceFiles.length > 0 && (
              <div className="review-box">
                {referenceFiles.map((file) => (
                  <span key={`${file.name}-${file.size}`}>
                    {file.name} · {(file.size / 1024 / 1024).toFixed(1)} MB
                  </span>
                ))}
              </div>
            )}
          </FormSection>
        )}
        {step === 4 && (
          <FormSection
            title="Ready to submit?"
            description="Review the information before creating the case."
          >
            <div className="review-box">
              <strong>
                {form.firstName} {form.lastName}
              </strong>
              <span>
                {form.city}, {form.state} ·{' '}
                {form.lastSeenAt ? new Date(form.lastSeenAt).toLocaleString() : 'Date not provided'}
              </span>
              <span>Guardian: {form.guardianName}</span>
              <span>
                {referenceFiles.length} reference photograph{referenceFiles.length === 1 ? '' : 's'}{' '}
                attached
              </span>
            </div>
          </FormSection>
        )}
        {error && (
          <p className="error registration-error" role="alert">
            {error}
          </p>
        )}
        <div className="form-actions">
          <button
            className="text-link"
            disabled={step === 1 || saving}
            onClick={() => {
              setError('');
              setStep(step - 1);
            }}
          >
            <Icons.ArrowLeft size={15} /> Previous
          </button>
          {step < 4 ? (
            <Button onClick={() => validateStep() && setStep(step + 1)} icon={Icons.ArrowRight}>
              Continue
            </Button>
          ) : (
            <Button onClick={saving ? undefined : createCase} icon={Icons.Check}>
              {saving ? 'Creating case…' : 'Create case'}
            </Button>
          )}
        </div>
      </Card>
    </>
  );
}

export function CctvPage() {
  const [submitting, setSubmitting] = useState(false);
  const [submitted, setSubmitted] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const [cameraName, setCameraName] = useState('');
  const [location, setLocation] = useState('');
  const [city, setCity] = useState('New Delhi');
  const [error, setError] = useState('');
  const [uploadKey, setUploadKey] = useState(0);
  const begin = async () => {
    setError('');
    if (!file || !cameraName.trim() || !location.trim() || !city.trim()) {
      setError('Add the footage, camera name, location, and city before submitting.');
      return;
    }
    setSubmitting(true);
    const form = new FormData();
    form.append('file', file);
    form.append('camera_name', cameraName.trim());
    form.append(
      'location',
      JSON.stringify({
        type: 'Point',
        address: location.trim(),
        city: city.trim(),
        state: city.trim().toLowerCase() === 'new delhi' ? 'Delhi' : undefined,
        country: 'India',
      }),
    );
    try {
      await api.cctv.upload(form);
      setSubmitted(true);
    } catch {
      setError('Unable to upload the footage. Check the officer session and try again.');
    } finally {
      setSubmitting(false);
    }
  };
  return (
    <>
      <PageHeader
        eyebrow="Workspace / CCTV"
        title="Upload CCTV footage"
        description="Submit footage for FaceLink to process against active cases."
      />
      <Card className="cctv-card">
        {submitted ? (
          <div className="processing-state">
            <Icons.CheckCircle2 size={32} />
            <h2>Footage submitted</h2>
            <p>
              FaceLink has accepted the upload and will add any AI suggestions to the officer
              workspace.
            </p>
            <Button
              variant="secondary"
              onClick={() => {
                setSubmitted(false);
                setFile(null);
                setCameraName('');
                setLocation('');
                setUploadKey((current) => current + 1);
              }}
            >
              Upload another file
            </Button>
          </div>
        ) : (
          <>
            <UploadZone key={uploadKey} kind="video" onFileChange={setFile} />
            <div className="upload-fields">
              <label className="field">
                <span>Camera name</span>
                <input
                  value={cameraName}
                  onChange={(event) => setCameraName(event.target.value)}
                  placeholder="e.g. Delhi Gate Camera 01"
                />
              </label>
              <label className="field">
                <span>Location or landmark</span>
                <input
                  value={location}
                  onChange={(event) => setLocation(event.target.value)}
                  placeholder="e.g. Delhi Gate, Old Delhi"
                />
              </label>
              <label className="field">
                <span>City</span>
                <input
                  value={city}
                  onChange={(event) => setCity(event.target.value)}
                  placeholder="New Delhi"
                />
              </label>
            </div>
            {error && <small className="error">{error}</small>}
            <div className="form-submit">
              <span className="muted-note">
                <Icons.ShieldCheck size={15} /> Footage is encrypted during upload.
              </span>
              <Button icon={Icons.CloudUpload} onClick={begin} disabled={submitting}>
                {submitting ? 'Uploading footage…' : 'Submit footage'}
              </Button>
            </div>
          </>
        )}
      </Card>
    </>
  );
}

export function Surveillance() {
  const [cameras, setCameras] = useState<any[]>([]);
  const [detections, setDetections] = useState<any[]>([]);
  const [selected, setSelected] = useState<string>();
  const [busy, setBusy] = useState<string>();
  const [showAdd, setShowAdd] = useState(false);
  const [cameraError, setCameraError] = useState('');
  const [savingCamera, setSavingCamera] = useState(false);
  const [previewError, setPreviewError] = useState('');
  const [previewUrl, setPreviewUrl] = useState('');
  const previewUrlRef = useRef('');
  const [newCamera, setNewCamera] = useState({
    name: 'Laptop Webcam',
    camera_type: 'webcam',
    source: '0',
    city: 'New Delhi',
    state: 'Delhi',
  });

  const refresh = useCallback(
    () =>
      Promise.all([api.surveillance.cameras(), api.surveillance.detections()])
        .then(([cameraData, detectionData]) => {
          const nextCameras = cameraData.cameras || [];
          setCameras(nextCameras);
          setDetections(detectionData.items || []);
          const preferredCamera =
            nextCameras.find((camera: any) => ['online', 'connecting'].includes(camera.status)) ||
            nextCameras[0];
          if (preferredCamera)
            setSelected((current) =>
              current && nextCameras.some((camera: any) => camera.camera_id === current)
                ? current
                : preferredCamera.camera_id,
            );
        })
        .catch(() => undefined),
    [],
  );
  useEffect(() => {
    refresh();
    const timer = window.setInterval(refresh, 5000);
    return () => {
      window.clearInterval(timer);
    };
  }, [refresh]);

  const active = cameras.find((camera) => camera.camera_id === selected) || cameras[0];
  const activeCameraId = active?.camera_id as string | undefined;
  const activeCameraStatus = active?.status as string | undefined;
  useEffect(() => {
    let disposed = false;
    let timer: number | undefined;
    const clearPreview = () => {
      if (previewUrlRef.current) URL.revokeObjectURL(previewUrlRef.current);
      previewUrlRef.current = '';
      setPreviewUrl('');
    };
    if (!activeCameraId || activeCameraStatus !== 'online') {
      clearPreview();
      return;
    }
    const loadSnapshot = async () => {
      try {
        const frame = await api.surveillance.snapshot(activeCameraId);
        if (disposed) return;
        const nextUrl = URL.createObjectURL(frame);
        if (previewUrlRef.current) URL.revokeObjectURL(previewUrlRef.current);
        previewUrlRef.current = nextUrl;
        setPreviewUrl(nextUrl);
        setPreviewError('');
      } catch (error: any) {
        if (!disposed && error?.response?.status !== 409) {
          setPreviewError('Waiting for a frame from the managed camera service.');
        }
      }
    };
    void loadSnapshot();
    timer = window.setInterval(() => void loadSnapshot(), 750);
    return () => {
      disposed = true;
      if (timer) window.clearInterval(timer);
      clearPreview();
    };
  }, [activeCameraId, activeCameraStatus]);
  const command = async (cameraId: string, action: 'start' | 'stop' | 'reconnect') => {
    setBusy(cameraId);
    setCameraError('');
    try {
      await api.surveillance[action](cameraId);
      await refresh();
    } catch (requestError: any) {
      const detail = requestError?.response?.data?.detail;
      setCameraError(typeof detail === 'string' ? detail : `Unable to ${action} the camera.`);
    } finally {
      setBusy(undefined);
    }
  };
  const deleteCamera = async (cameraId: string) => {
    if (!window.confirm('Delete this camera configuration and its track history?')) return;
    setBusy(cameraId);
    setCameraError('');
    try {
      await api.surveillance.deleteCamera(cameraId);
      setSelected(undefined);
      await refresh();
    } catch (requestError: any) {
      const detail = requestError?.response?.data?.detail;
      setCameraError(typeof detail === 'string' ? detail : 'Camera could not be deleted.');
    } finally {
      setBusy(undefined);
    }
  };
  const addCamera = async () => {
    if (!localStorage.getItem('facelink_access_token')) {
      setCameraError(
        'Officer login is required to register a camera. Open Officer Login and sign in first.',
      );
      return;
    }
    if (!newCamera.name.trim() || !newCamera.source.trim()) {
      setCameraError('Enter a camera name and source. Use 0 for the laptop webcam.');
      return;
    }
    setSavingCamera(true);
    setCameraError('');
    try {
      await api.surveillance.createCamera({
        name: newCamera.name.trim(),
        camera_type: newCamera.camera_type,
        source: newCamera.source.trim(),
        location: { city: newCamera.city.trim(), state: newCamera.state.trim() },
      });
      setNewCamera({
        name: 'Laptop Webcam',
        camera_type: 'webcam',
        source: '0',
        city: 'New Delhi',
        state: 'Delhi',
      });
      setShowAdd(false);
      await refresh();
    } catch (requestError: any) {
      const detail = requestError?.response?.data?.detail;
      const validationDetail = Array.isArray(detail)
        ? detail
            .map(
              (item: { loc?: string[]; msg?: string }) =>
                `${item.loc?.slice(-1)[0] || 'field'}: ${item.msg || 'invalid value'}`,
            )
            .join(' ')
        : '';
      setCameraError(
        requestError?.response?.status === 401
          ? 'Your officer session expired. Please sign in again before registering a camera.'
          : typeof detail === 'string'
            ? detail
            : validationDetail
              ? validationDetail
              : requestError?.response?.status
                ? `Camera registration failed (HTTP ${requestError.response.status}). Please retry.`
                : 'Unable to reach the FaceLink backend. Confirm localhost:8000 is running and retry.',
      );
    } finally {
      setSavingCamera(false);
    }
  };
  const reviewDetection = async (detectionId: string, decision: 'reviewed' | 'dismissed') => {
    await api.surveillance.review(detectionId, decision);
    await refresh();
  };
  return (
    <>
      <PageHeader
        eyebrow="Workspace / Live surveillance"
        title="Live AI surveillance"
        description="Monitor registered cameras and review AI detections across all missing-person cases."
        action={
          <>
            <span className="live-indicator">
              <i /> {cameras.filter((camera) => camera.status === 'online').length} cameras online
            </span>
            <Button icon={Icons.Plus} onClick={() => setShowAdd((value) => !value)}>
              Add camera
            </Button>
          </>
        }
      />
      {showAdd && (
        <Card className="camera-form">
          <div className="card-heading">
            <div>
              <h2>Register camera source</h2>
              <p>Use a webcam index, Android IP Camera URL, USB index, or RTSP URL.</p>
            </div>
          </div>
          <div className="upload-fields">
            <label className="field">
              <span>Camera name</span>
              <input
                value={newCamera.name}
                onChange={(event) => setNewCamera({ ...newCamera, name: event.target.value })}
                placeholder="Delhi Gate Camera 01"
              />
            </label>
            <label className="field">
              <span>Camera type</span>
              <select
                value={newCamera.camera_type}
                onChange={(event) =>
                  setNewCamera({ ...newCamera, camera_type: event.target.value })
                }
              >
                <option value="webcam">Laptop webcam</option>
                <option value="usb">USB camera</option>
                <option value="ip_camera">Android IP camera</option>
                <option value="rtsp">RTSP CCTV</option>
              </select>
            </label>
            <label className="field">
              <span>Source</span>
              <input
                value={newCamera.source}
                onChange={(event) => setNewCamera({ ...newCamera, source: event.target.value })}
                placeholder="0 or rtsp://..."
              />
            </label>
            <label className="field">
              <span>City</span>
              <input
                value={newCamera.city}
                onChange={(event) => setNewCamera({ ...newCamera, city: event.target.value })}
              />
            </label>
          </div>
          {cameraError && (
            <p className="error camera-error" role="alert">
              {cameraError}
            </p>
          )}
          <Button onClick={savingCamera ? undefined : addCamera} icon={Icons.Check}>
            {savingCamera ? 'Saving camera…' : 'Save camera'}
          </Button>
        </Card>
      )}
      {cameraError && !showAdd && (
        <p className="error camera-error" role="alert">
          {cameraError}
        </p>
      )}
      <div className="surveillance-layout">
        <Card className="camera-card">
          <div className="camera-head">
            <div>
              <span className="live-pill">
                <i /> {active?.status === 'online' ? 'LIVE' : 'OFFLINE'}
              </span>
              <h2>{active?.name || 'No camera registered'}</h2>
              <p>
                {active?.location?.city || 'Add a webcam, IP camera, USB camera, or RTSP source.'}
              </p>
            </div>
          </div>
          <div className="camera-feed">
            <div className="feed-grid" />
            {active?.status === 'online' && (
              <>
                {previewUrl && (
                  <img className="camera-preview" src={previewUrl} alt="Live camera stream" />
                )}
                <div className="camera-preview-status">
                  <span className="live-pill">
                    <i /> LIVE
                  </span>
                  <small>{active.fps || 0} FPS Â· AI recognition active</small>
                </div>
                {previewError ? (
                  <div className="camera-preview-error">{previewError}</div>
                ) : !previewUrl ? (
                  <div className="camera-preview-error">Loading live camera stream…</div>
                ) : null}
              </>
            )}
            <div className={`feed-center ${active?.status === 'online' ? 'camera-feed-hint' : ''}`}>
              <Icons.Radio size={26} />
              <span>
                {active?.status === 'online' ? 'AI pipeline active' : 'Camera feed unavailable'}
              </span>
              <small>
                {active
                  ? `${active.fps || 0} FPS · ${active.connection_health || 'not started'}`
                  : 'Register a camera to begin'}
              </small>
            </div>
          </div>
          <div className="camera-controls">
            {active && (active.status === 'online' || active.status === 'connecting') ? (
              <button onClick={() => command(active.camera_id, 'stop')} disabled={!!busy}>
                <Icons.Square size={15} /> Stop camera
              </button>
            ) : active ? (
              <button onClick={() => command(active.camera_id, 'start')} disabled={!!busy}>
                <Icons.Play size={15} /> Start camera
              </button>
            ) : null}
            {active && (
              <button onClick={() => command(active.camera_id, 'reconnect')} disabled={!!busy}>
                <Icons.RefreshCw size={15} /> Reconnect
              </button>
            )}
            {active && (
              <button
                className="camera-delete-button"
                onClick={() => deleteCamera(active.camera_id)}
                disabled={!!busy}
              >
                <Icons.Trash2 size={15} /> Delete camera
              </button>
            )}
          </div>
        </Card>
        <Card>
          <div className="card-heading">
            <div>
              <h2>Camera management</h2>
              <p>Independent streams with frame skipping and cooldown protection.</p>
            </div>
          </div>
          <div className="detection-list">
            {cameras.length ? (
              cameras.map((camera) => (
                <button
                  className={`camera-list-row ${camera.camera_id === active?.camera_id ? 'selected' : ''}`}
                  key={camera.camera_id}
                  onClick={() => setSelected(camera.camera_id)}
                >
                  <span className={`status-dot ${camera.status}`} />
                  <span>
                    <strong>{camera.name}</strong>
                    <small>
                      {camera.camera_type} · {camera.location?.city || 'India'}
                    </small>
                  </span>
                  <b>{camera.fps || 0} FPS</b>
                </button>
              ))
            ) : (
              <EmptyState
                title="No cameras configured"
                text="Register a camera source to start live recognition."
              />
            )}
          </div>
        </Card>
      </div>
      <Card>
        <div className="card-heading">
          <div>
            <h2>Recent detections</h2>
            <p>Alerts are generated once per person and camera during the cooldown window.</p>
          </div>
          <span className="badge badge-active">{detections.length} recent</span>
        </div>
        <div className="detection-list">
          {detections.length ? (
            detections.slice(0, 8).map((detection) => (
              <div key={detection.detection_id}>
                <span className="detection-avatar">
                  <Icons.ScanFace size={16} />
                </span>
                <span>
                  <strong>{detection.person_name}</strong>
                  <small>
                    Track #{detection.track_id || '—'} · {detection.camera_name}
                  </small>
                  <small>
                    {detection.camera_name} · {Math.round(Number(detection.confidence || 0) * 100)}%
                    confidence
                  </small>
                </span>
                <small>{new Date(detection.timestamp).toLocaleTimeString('en-IN')}</small>
                <span className="detection-actions">
                  {detection.case_id && (
                    <Link to={`/officer/cases/${detection.case_id}`}>View case</Link>
                  )}
                  {detection.officer_status === 'unreviewed' && (
                    <button onClick={() => reviewDetection(detection.detection_id, 'reviewed')}>
                      Review
                    </button>
                  )}
                </span>
              </div>
            ))
          ) : (
            <EmptyState
              title="No confirmed detections"
              text="High-confidence matches from active cameras will appear here."
            />
          )}
        </div>
      </Card>
    </>
  );
}

export function Analytics() {
  const [data, setData] = useState<{
    cases_total?: number;
    active_cases?: number;
    matches_total?: number;
    sightings_total?: number;
    case_statuses?: { _id?: string; count?: number }[];
  }>({});

  useEffect(() => {
    api.analytics
      .dashboard()
      .then(setData)
      .catch(() => setData({}));
  }, []);

  const statuses = data.case_statuses || [];
  const maximum = Math.max(...statuses.map((item) => item.count || 0), 1);
  return (
    <>
      <PageHeader
        eyebrow="Workspace / Analytics"
        title="Analytics"
        description="Live operational totals from the connected FaceLink database."
      />
      <div className="stat-grid">
        {[
          [String(data.sightings_total ?? 0), 'Reports received'],
          [String(data.matches_total ?? 0), 'AI matches'],
          [String(data.active_cases ?? 0), 'Active cases'],
          [String(data.cases_total ?? 0), 'All registered cases'],
        ].map(([value, label]) => (
          <Card key={label}>
            <span className="stat-label">{label}</span>
            <strong className="stat-value">{value}</strong>
            <span className="stat-foot">Current database total</span>
          </Card>
        ))}
      </div>
      <Card>
        <div className="card-heading">
          <div>
            <h2>Case status distribution</h2>
            <p>Current case workload by status</p>
          </div>
        </div>
        {statuses.length ? (
          <div className="bar-chart">
            {statuses.map((item) => (
              <div key={item._id || 'unknown'}>
                <span className="bar-group">
                  <i style={{ height: `${((item.count || 0) / maximum) * 100}%` }} />
                </span>
                <small>{String(item._id || 'Other').replaceAll('_', ' ')}</small>
              </div>
            ))}
          </div>
        ) : (
          <EmptyState
            title="No analytics data"
            text="Create cases and reports to populate analytics."
          />
        )}
      </Card>
    </>
  );
}

export function Notifications() {
  const [items, setItems] = useState<
    {
      notification_id: string;
      title: string;
      message: string;
      created_at: string;
      is_read?: boolean;
    }[]
  >([]);
  const [loading, setLoading] = useState(true);

  const loadNotifications = async () => {
    setLoading(true);
    try {
      const response = await api.notifications.list();
      setItems(response.items || []);
    } catch {
      setItems([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadNotifications();
  }, []);

  const handleMarkRead = async (notificationId: string) => {
    try {
      await api.notifications.markRead(notificationId);
      setItems((current) =>
        current.map((item) =>
          item.notification_id === notificationId ? { ...item, is_read: true } : item,
        ),
      );
      window.dispatchEvent(new CustomEvent('facelink:refresh-unread'));
    } catch {
      // keep the existing item visible; the next refresh will reconcile the state
    }
  };

  return (
    <>
      <PageHeader
        eyebrow="Workspace / Notifications"
        title="Notifications"
        description="Stay close to the updates that need your attention."
      />
      <Card>
        <div className="notification-list">
          {items.map((item) => (
            <div className="notification-row" key={item.notification_id}>
              <span className="notification-icon teal">
                <Icons.Bell size={17} />
              </span>
              <div>
                <strong>
                  {item.title}
                  {!item.is_read && <span className="nav-count alert">New</span>}
                </strong>
                <p>{item.message}</p>
                <small>{new Date(item.created_at).toLocaleString()}</small>
              </div>
              {!item.is_read && (
                <button
                  className="btn btn-secondary"
                  type="button"
                  onClick={() => void handleMarkRead(item.notification_id)}
                >
                  Mark read
                </button>
              )}
            </div>
          ))}
          {!items.length && (
            <EmptyState
              title={loading ? 'Loading notifications' : 'No notifications'}
              text={
                loading
                  ? 'Fetching connected notification records.'
                  : 'New case and surveillance alerts will appear here.'
              }
            />
          )}
        </div>
      </Card>
    </>
  );
}

export function Profile() {
  const [officer, setOfficer] = useState<{
    first_name?: string;
    last_name?: string;
    email?: string;
    role?: string;
    phone?: string;
    department?: { name?: string };
  } | null>(null);

  useEffect(() => {
    api.auth
      .me()
      .then(setOfficer)
      .catch(() => setOfficer(null));
  }, []);

  const name = officer ? `${officer.first_name || ''} ${officer.last_name || ''}`.trim() : '';
  return (
    <>
      <PageHeader
        eyebrow="Workspace / Settings"
        title="Profile & preferences"
        description="View the authenticated officer record and current workspace policy."
      />
      {officer ? (
        <div className="profile-layout">
          <Card>
            <div className="profile-edit-head">
              <Avatar name={name || 'Officer'} size="lg" />
              <div>
                <h2>{name || 'Officer'}</h2>
                <p>
                  {officer.role || 'Authorized officer'} ·{' '}
                  {officer.department?.name || 'Department not set'}
                </p>
              </div>
            </div>
            <div className="info-grid">
              <div>
                <span>Work email</span>
                <strong>{officer.email || 'Not available'}</strong>
              </div>
              <div>
                <span>Phone</span>
                <strong>{officer.phone || 'Not available'}</strong>
              </div>
              <div>
                <span>Role</span>
                <strong>{officer.role || 'Not available'}</strong>
              </div>
              <div>
                <span>Department</span>
                <strong>{officer.department?.name || 'Not available'}</strong>
              </div>
            </div>
          </Card>
          <Card>
            <FormSection
              title="Workspace policy"
              description="These settings are enforced by connected services."
            >
              <div className="preference-row">
                <span>
                  <strong>Officer verification</strong>
                  <small>AI suggestions never make a final case decision.</small>
                </span>
                <Badge>Active</Badge>
              </div>
              <div className="preference-row">
                <span>
                  <strong>Notification delivery</strong>
                  <small>
                    Case and surveillance alerts are available in the notifications workspace.
                  </small>
                </span>
                <Badge>Active</Badge>
              </div>
            </FormSection>
          </Card>
        </div>
      ) : (
        <EmptyState
          title="Officer profile unavailable"
          text="Sign in again to load the current officer record."
        />
      )}
    </>
  );
}
