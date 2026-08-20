import { useState, type ElementType, type ReactNode } from 'react';
import { Check, FileImage, FileVideo, X } from 'lucide-react';

export type ButtonVariant = 'primary' | 'secondary';

export function Button({ children, variant = 'primary', icon: Icon, type = 'button', onClick, className = '', disabled = false }: { children: ReactNode; variant?: ButtonVariant; icon?: ElementType; type?: 'button' | 'submit'; onClick?: () => void; className?: string; disabled?: boolean }) {
  return <button type={type} onClick={onClick} className={`btn btn-${variant} ${className}`} disabled={disabled}>{Icon && <Icon size={16} />}{children}</button>;
}

export function Badge({ children }: { children: string }) { return <span className={`badge badge-${children.toLowerCase().replaceAll(' ', '-')}`}>{children}</span>; }
export function Card({ children, className = '' }: { children: ReactNode; className?: string }) { return <section className={`card ${className}`}>{children}</section>; }
export function PageHeader({ eyebrow, title, description, action }: { eyebrow?: string; title: string; description?: string; action?: ReactNode }) { return <div className="page-header"><div>{eyebrow && <p className="eyebrow">{eyebrow}</p>}<h1>{title}</h1>{description && <p className="page-description">{description}</p>}</div>{action}</div>; }
export function Avatar({ src, name, size = 'md' }: { src?: string; name: string; size?: string }) { return src ? <img className={`avatar avatar-${size}`} src={src} alt={name} /> : <span className={`avatar avatar-${size} avatar-fallback`}>{name.split(' ').map((part) => part[0]).join('')}</span>; }
export function EmptyState({ title, text, icon: Icon }: { title: string; text: string; icon?: ElementType }) { return <div className="empty-state">{Icon && <Icon size={28} />}<h3>{title}</h3><p>{text}</p></div>; }
export function UploadZone({ kind = 'image', onFileChange }: { kind?: 'image' | 'video'; onFileChange?: (file: File | null) => void }) { const [file, setFile] = useState<File | null>(null); const changeFile = (nextFile: File | null) => { setFile(nextFile); onFileChange?.(nextFile); }; return <label className={`upload-zone ${file ? 'has-file' : ''}`}><input type="file" accept={kind === 'image' ? 'image/*' : 'video/*'} onChange={(e) => changeFile(e.target.files?.[0] || null)} />{file ? <><Check className="upload-check" /><strong>{file.name}</strong><span>{(file.size / 1024 / 1024).toFixed(1)} MB · Ready for review</span><button type="button" onClick={(e) => { e.preventDefault(); changeFile(null); }} className="upload-remove"><X size={14} /> Remove</button></> : <><span className="upload-icon">{kind === 'image' ? <FileImage size={24} /> : <FileVideo size={24} />}</span><strong>Drop your {kind} here, or <em>browse</em></strong><span>{kind === 'image' ? 'JPG, PNG up to 10MB' : 'MP4, MOV up to 500MB'}</span></>}</label>; }
