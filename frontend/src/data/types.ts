export type Status =
  | 'Critical'
  | 'Active'
  | 'Under review'
  | 'Resolved'
  | 'New'
  | 'Pending';

export type Case = {
  id: string;
  name: string;
  age: number;
  city: string;
  lastSeen: string;
  status: Status;
  priority: string;
  image: string;
  referenceImages: string[];
  updated: string;
};
