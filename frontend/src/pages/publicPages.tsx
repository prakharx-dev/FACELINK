import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import * as Icons from 'lucide-react';
import { Button, Card, UploadZone } from '@/components/ui';
import { PublicNav } from '@/components/layouts';
import { api } from '@/services/api';

const sightingSchema = z.object({
  location: z.string().min(3, 'Please add a location.'),
  description: z.string().min(10, 'Please add a few details about what you saw.'),
});

export function Landing() {
  const steps = [
    [
      '01',
      Icons.ClipboardList,
      'Register a missing person',
      'Officers create a structured case with personal details and reference photographs.',
    ],
    [
      '02',
      Icons.Sparkles,
      'Generate a face signature',
      'FaceLink securely extracts a deep facial embedding for future matching.',
    ],
    [
      '03',
      Icons.Upload,
      'Report a public sighting',
      'Citizens can anonymously share an image or video after spotting someone.',
    ],
    [
      '04',
      Icons.Radio,
      'Monitor live surveillance',
      'Connect CCTV, webcam, IP camera, or RTSP feeds for continuous monitoring.',
    ],
    [
      '05',
      Icons.Search,
      'Find potential matches',
      'High-speed vector search returns likely matches with confidence scores.',
    ],
    [
      '06',
      Icons.ShieldCheck,
      'Verify with an officer',
      'AI assists the investigation, while the final decision remains human-led.',
    ],
    [
      '07',
      Icons.Bell,
      'Update and notify',
      'Confirmed cases are updated and complainants can be notified securely.',
    ],
  ] as const;
  return (
    <div className="public-page">
      <PublicNav />
      <main>
        <section className="hero-section">
          <div className="hero-copy">
            <div className="status-line">
              <span className="pulse-dot" />
              AI-powered missing person identification for India
            </div>
            <h1>
              See the signal.
              <br />
              <span>Bring them home.</span>
            </h1>
            <p>
              FaceLink helps Indian police teams coordinate missing-person investigations, public
              sightings, facial recognition, CCTV review, and live surveillance in one secure
              workspace.
            </p>
            <div className="hero-actions">
              <Link to="/report" className="btn btn-primary">
                Report a public sighting <Icons.ArrowRight size={16} />
              </Link>
              <Link to="/officer/login" className="btn btn-secondary">
                Officer login <Icons.ArrowRight size={16} />
              </Link>
            </div>
            <div className="trust-note">
              <Icons.ShieldCheck size={16} /> Secure by design. Built for verified law enforcement
              teams.
            </div>
          </div>
          <div className="hero-visual">
            <div className="hero-case-preview">
              <div className="case-preview-top">
                <div><span className="preview-live-dot" /> FaceLink AI workspace</div>
                <span>Officer-led review</span>
              </div>
              <div className="case-preview-content">
                <div className="case-preview-photo">
                  <div className="portrait-silhouette"><Icons.UserRound size={68} /></div>
                  <span className="face-scan-line" />
                  <span className="photo-label"><Icons.ScanFace size={13} /> Face signature protected</span>
                </div>
                <div className="case-preview-info">
                  <p className="preview-eyebrow">Connected investigation</p>
                  <h3>Secure case workflow</h3>
                  <span className="preview-location"><Icons.MapPin size={13} /> India-focused coordination</span>
                  <div className="preview-divider" />
                  <div className="preview-signal"><span><Icons.Camera size={14} /> Sighting evidence</span><strong>Securely reviewed</strong></div>
                  <div className="preview-match"><span><Icons.Sparkles size={14} /> AI suggestion</span><strong>Officer verified</strong></div>
                </div>
              </div>
              <div className="case-preview-footer"><span><Icons.CheckCircle2 size={14} /> Human review required</span><span><Icons.Radio size={14} /> Live monitoring ready</span></div>
            </div>
          </div>
        </section>
        <section className="stats-strip">
          <div>
            <strong>Human-led</strong>
            <span>final case decisions</span>
          </div>
          <div>
            <strong>AI-assisted</strong>
            <span>face-match review</span>
          </div>
          <div>
            <strong>Secure</strong>
            <span>media and case records</span>
          </div>
          <div>
            <strong>Connected</strong>
            <span>public, CCTV, and live signals</span>
          </div>
        </section>
        <section id="how-it-works" className="section how-it-works-section">
          <div className="section-heading">
            <p className="eyebrow">How FaceLink works</p>
            <h2>
              From first report to
              <br />
              informed action.
            </h2>
            <p className="workflow-intro">
              A clear, officer-led process that combines AI speed with human judgment at every
              important moment.
            </p>
          </div>
          <div className="workflow premium-workflow">
            {steps.map(([number, Icon, title, text], index) => (
              <div className={`workflow-card workflow-card-${index + 1}`} key={number}>
                <span className="workflow-number">{number}</span>
                <span className="workflow-icon">
                  <Icon size={22} />
                </span>
                <h3>{title}</h3>
                <p>{text}</p>
                {index === 2 && <small className="workflow-branch">OR</small>}
              </div>
            ))}
          </div>
          <div className="workflow-callout">
            <Icons.ShieldCheck size={21} />
            <div>
              <h3>AI Assists. Officers Decide.</h3>
              <p>
                FaceLink accelerates identification while ensuring every final decision is verified
                by an authorized officer for accuracy and trust.
              </p>
            </div>
          </div>
        </section>
        <section id="features" className="feature-section">
          <div className="section-heading">
            <p className="eyebrow">One connected workspace</p>
            <h2>
              Everything your team needs
              <br />
              to move with confidence.
            </h2>
          </div>
          <div className="feature-grid">
            {[
              ['AI face recognition', Icons.Sparkles],
              ['Live surveillance', Icons.Radio],
              ['CCTV analysis', Icons.Video],
              ['Fast vector search', Icons.Zap],
              ['Case management', Icons.ClipboardList],
              ['Actionable alerts', Icons.Bell],
            ].map(([title, Icon]) => (
              <div key={title as string}>
                <span className="feature-icon">
                  <Icon size={20} />
                </span>
                <h3>{title as string}</h3>
                <p>
                  Keep important signals, decisions, and updates connected in one trusted workflow.
                </p>
              </div>
            ))}
          </div>
        </section>
        <section className="cta-section">
          <div>
            <p className="eyebrow">Ready when your team is</p>
            <h2>
              Better signals.
              <br />
              <span>Faster decisions.</span>
            </h2>
            <p>Bring cases, sightings, and intelligent search into one trusted workflow.</p>
          </div>
          <div className="hero-actions">
            <Link to="/officer/login" className="btn btn-primary">
              Open officer workspace <Icons.ArrowRight size={16} />
            </Link>
            <Link to="/report" className="text-link">
              Report a sighting <Icons.ChevronRight size={15} />
            </Link>
          </div>
        </section>
      </main>
      <footer className="public-footer">
        <Link className="brand" to="/">
          <span className="brand-mark">
            <Icons.ShieldCheck size={17} />
          </span>
          <span>
            Face<span>Link</span>
          </span>
        </Link>
                <span>© 2024 FaceLink. Built for safer communities across India.</span>
        <span>Privacy · Safety · Contact</span>
      </footer>
    </div>
  );
}

export function ReportPage() {
  const [done, setDone] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const [submitError, setSubmitError] = useState('');
  const [reference, setReference] = useState('');
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<{ location: string; description: string }>({ resolver: zodResolver(sightingSchema) });
  const submit = async (values: { location: string; description: string }) => {
    setSubmitError('');
    if (!file) {
      setSubmitError('Attach an image before submitting the sighting.');
      return;
    }
    const form = new FormData();
    form.append(
      'location',
      JSON.stringify({ type: 'Point', address: values.location, country: 'India' }),
    );
    form.append('description', values.description);
    form.append('is_anonymous', 'true');
    form.append('source', 'public');
    form.append('files', file);
    try {
      const created = await api.sightings.create(form);
      setReference(String(created.sighting_id || ''));
      setDone(true);
    } catch {
      setSubmitError('Unable to submit the sighting. Check the connection and try again.');
    }
  };
  if (done) return <SuccessPage reference={reference} />;
  return (
    <div className="public-page">
      <PublicNav />
      <main className="public-form-page">
        <Link className="back-link" to="/">
          <Icons.ArrowLeft size={15} /> Back to FaceLink
        </Link>
        <div className="form-intro">
          <p className="eyebrow">Community report</p>
          <h1>Report a sighting</h1>
          <p>Share what you know and a verified officer will review your report.</p>
        </div>
        <form onSubmit={handleSubmit(submit)}>
          <Card>
            <div className="form-section-heading">
              <span>01</span>
              <div>
                <h2>What did you see?</h2>
                <p>Upload a clear photo that officers can review.</p>
              </div>
            </div>
            <UploadZone kind="image" onFileChange={setFile} />
          </Card>
          <Card>
            <div className="form-section-heading">
              <span>02</span>
              <div>
                <h2>Tell us where and when</h2>
                <p>Even an approximate location helps narrow the search.</p>
              </div>
            </div>
            <label className="field">
              <span>Location</span>
              <input placeholder="Address, landmark, or area" {...register('location')} />
              {errors.location && <small className="error">{errors.location.message}</small>}
            </label>
            <label className="field">
              <span>Description</span>
              <textarea rows={5} placeholder="What did you notice?" {...register('description')} />
              {errors.description && <small className="error">{errors.description.message}</small>}
            </label>
            {submitError && <small className="error">{submitError}</small>}
          </Card>
          <div className="form-submit">
            <span>
              <Icons.ShieldCheck size={16} /> Shared securely with verified officers.
            </span>
            <Button type="submit" icon={Icons.ArrowRight}>
              Submit report
            </Button>
          </div>
        </form>
      </main>
    </div>
  );
}

export function SuccessPage({ reference }: { reference: string }) {
  return (
    <div className="public-page">
      <PublicNav />
      <main className="success-page">
        <div className="success-icon">
          <Icons.Check size={28} />
        </div>
        <p className="eyebrow">Report received</p>
        <h1>
          Thank you for
          <br />
          <span>looking out.</span>
        </h1>
        <p>
          Your report has been securely submitted. A verified officer will review the details and
          follow up if needed.
        </p>
        {reference && (
          <div className="reference-code">
            Report reference <strong>{reference}</strong>
          </div>
        )}
        <Link to="/" className="btn btn-primary">
          Return to home <Icons.ArrowRight size={16} />
        </Link>
      </main>
    </div>
  );
}

export function Login() {
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const submit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError('');
    setLoading(true);
    const values = new FormData(event.currentTarget);
    try {
      await api.auth.login(String(values.get('email') || ''), String(values.get('password') || ''));
      window.location.assign('/officer/dashboard');
    } catch {
      setError('Unable to sign in. Check your officer credentials and try again.');
    } finally {
      setLoading(false);
    }
  };
  return (
    <div className="login-page">
      <div className="login-aside">
        <Link className="brand" to="/">
          <span className="brand-mark">
            <Icons.ShieldCheck size={17} />
          </span>
          <span>
            Face<span>Link</span>
          </span>
        </Link>
        <div>
          <p className="eyebrow">For verified teams</p>
          <h1>
            A clearer view
            <br />
            when it matters.
          </h1>
          <p>Coordinate cases, review matches, and move investigations forward.</p>
        </div>
      </div>
      <div className="login-form-wrap">
        <Link to="/" className="back-link">
          <Icons.ArrowLeft size={15} /> Back to public site
        </Link>
        <div className="login-form">
          <p className="eyebrow">Officer workspace</p>
          <h1>Welcome back</h1>
          <p>Sign in to continue to your workspace.</p>
          <form onSubmit={submit}>
            <label className="field">
              <span>Work email</span>
              <input name="email" type="email" placeholder="you@police.gov.in" required />
            </label>
            <label className="field">
              <span>Password</span>
              <input name="password" type="password" placeholder="Enter your password" required />
            </label>
            {error && <small className="error">{error}</small>}
            <Button type="submit" className="full-button" icon={Icons.LogIn}>
              {loading ? 'Signing in…' : 'Sign in'}
            </Button>
          </form>
        </div>
      </div>
    </div>
  );
}

export function NotFound() {
  return (
    <div className="not-found">
      <span className="brand-mark">
        <Icons.ShieldCheck size={18} />
      </span>
      <p className="eyebrow">404 error</p>
      <h1>
        That page went
        <br />
        <span>missing.</span>
      </h1>
      <p>We couldn’t find the page you were looking for.</p>
      <Link to="/" className="btn btn-primary">
        Return home <Icons.ArrowRight size={16} />
      </Link>
    </div>
  );
}
