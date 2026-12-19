"use client";

// nothing to see my nig
import { useEffect, useState } from "react";

import Modal from "./Modal";
import Logo1 from "@/app/landingpage/_components/Logo1";
import Image from "next/image";

interface SecretModalModalProps {
  open: boolean;
  onClose: () => void;
  onGoogleCredential?: (credential: string) => void | Promise<void>;
  onGoogleError?: (message: string) => void;
}

interface GitHubUser {
  login: string;
  id: number;
  node_id: string;
  avatar_url: string;
  gravatar_id: string | null;
  url: string;
  html_url: string;
  followers_url: string;
  following_url: string;
  gists_url: string;
  starred_url: string;
  subscriptions_url: string;
  organizations_url: string;
  repos_url: string;
  events_url: string;
  received_events_url: string;
  type: "User" | "Organization" | string;
  user_view_type: string;
  site_admin: boolean;
  name: string | null;
  company: string | null;
  blog: string | null;
  location: string | null;
  email: string | null;
  hireable: boolean | null;
  bio: string | null;
  twitter_username: string | null;
  public_repos: number;
  public_gists: number;
  followers: number;
  following: number;
  created_at: string;
  updated_at: string;
}

interface VibeCoders {
  ghUsername: string;
  role: string;
  points: number;
}

interface AvatarPlacement {
  left: number;
  top: number;
}

const Rankings: VibeCoders[] = [
  {
    ghUsername: "catdoy0",
    role: "Backend",
    points: 3,
  },
  {
    ghUsername: "bodoniaellahue",
    role: "Frontend",
    points: 5,
  },
  {
    ghUsername: "4LJ3AN",
    role: "Firmware",
    points: 5,
  },
  {
    ghUsername: "joseph17061",
    role: "QA",
    points: 0,
  },
  {
    ghUsername: "Riri915",
    role: "PM",
    points: 0,
  },
  {
    ghUsername: "ruzellzur",
    role: "not found",
    points: 0,
  },
  {
    ghUsername: "shrwn0130",
    role: "Hardware",
    points: 0,
  },
  {
    ghUsername: "Taem-0",
    role: "Full Slack",
    points: 3,
  },
];

async function fetchGitHubUser(ghUsername: string): Promise<GitHubUser> {
  const response = await fetch(`https://api.github.com/users/${encodeURIComponent(ghUsername)}`);

  if (!response.ok) {
    throw new Error(`GitHub profile lookup failed for ${ghUsername}`);
  }

  const user: GitHubUser = await response.json();
  return user;
}

function getScorePosition(score: number, average: number, standardDeviation: number) {
  if (standardDeviation === 0) return 0.5;

  return Math.max(0, Math.min(1, 0.5 + (score - average) / (2 * standardDeviation)));
}

function createRandomPlacements(average: number, standardDeviation: number) {
  const placements: Record<string, AvatarPlacement> = {};
  const usedPositions: AvatarPlacement[] = [];
  const scorePositions = Rankings.map((coder) =>
    getScorePosition(coder.points, average, standardDeviation),
  );
  const lowestPosition = Math.min(...scorePositions);
  const highestPosition = Math.max(...scorePositions);
  const highestPoints = Math.max(...Rankings.map((coder) => coder.points));

  for (const [index, coder] of Rankings.entries()) {
    const rawPosition = scorePositions[index];
    const scorePosition = highestPosition === lowestPosition
      ? 0.5
      : (rawPosition - lowestPosition) / (highestPosition - lowestPosition);
    const ceilingBoost = coder.points === highestPoints ? 10 : 0;
    const centerTop = 78 - scorePosition * 70 - ceilingBoost;
    const deviation = 2 + (1 - Math.abs(scorePosition - 0.5) * 2) * 8;
    let placement: AvatarPlacement | undefined;

    for (let attempt = 0; attempt < 80; attempt += 1) {
      const candidate = {
        left: 20 + Math.random() * 72,
        top: Math.max(-3, Math.min(79, centerTop + (Math.random() - 0.5) * deviation)),
      };
      const overlaps = usedPositions.some((used) => {
        const horizontalDistance = (candidate.left - used.left) * 3;
        const verticalDistance = (candidate.top - used.top) * 3.2;
        return Math.hypot(horizontalDistance, verticalDistance) < 16;
      });

      if (!overlaps) {
        placement = candidate;
        break;
      }
    }

    placement ??= {
      left: 20 + Math.random() * 72,
      top: Math.max(-3, Math.min(79, centerTop + (Math.random() - 0.5) * deviation)),
    };
    placements[coder.ghUsername] = placement;
    usedPositions.push(placement);
  }

  return placements;
}

export default function SecretModal({
  open,
  onClose,
}: SecretModalModalProps) {
  const [profiles, setProfiles] = useState<Record<string, GitHubUser | null>>({});
  const [loadingProfiles, setLoadingProfiles] = useState(false);
  const [placements, setPlacements] = useState<Record<string, AvatarPlacement>>({});

  const totalPoints = Rankings.reduce((total, coder) => total + coder.points, 0);
  const averagePoints = totalPoints / Rankings.length;
  const variance = Rankings.reduce(
    (total, coder) => total + (coder.points - averagePoints) ** 2,
    0,
  ) / Rankings.length;
  const standardDeviation = Math.sqrt(variance);

  useEffect(() => {
    if (!open) return;

    let cancelled = false;
    setPlacements(createRandomPlacements(averagePoints, standardDeviation));
    setLoadingProfiles(true);

    async function loadProfiles() {
      const results = await Promise.all(
        Rankings.map(async ({ ghUsername }) => {
          try {
            return [ghUsername, await fetchGitHubUser(ghUsername)] as const;
          } catch {
            return [ghUsername, null] as const;
          }
        }),
      );

      if (cancelled) return;

      setProfiles(Object.fromEntries(results));
      setLoadingProfiles(false);
    }

    void loadProfiles();

    return () => {
      cancelled = true;
    };
  }, [open, averagePoints, standardDeviation]);

  const rankedCoders = [...Rankings].sort((first, second) => second.points - first.points);

  return (
    <Modal
      open={open}
      onClose={onClose}
      label="secret"
      className="modal-open"
      large
    >
      <div className="rounded-lg bg-[#003b39] p-6 text-white">
        <Logo1 />
      </div>

      <div className="space-y-4 p-6">

        <div
          className="relative h-96 overflow-hidden rounded-xl"
        >
          <div className="absolute inset-0 grid grid-rows-3">
            <div className="bg-green-500" />
            <div className="bg-yellow-400" />
            <div className="bg-red-500" />
          </div>
          <span className="absolute left-3 top-2 px-2 py-1 text-xs">vibes</span>
          <span className="absolute left-3 top-1/2 -translate-y-1/2 text-xs">ehh</span>
          <span className="absolute bottom-2 left-3 text-xs">cant code, no vibes</span>

          {rankedCoders.map((coder) => {
            const profile = profiles[coder.ghUsername];
            const placement = placements[coder.ghUsername];
            if (!placement) return null;

            const avatar = profile ? (
              <Image
                src={profile.avatar_url}
                alt={`${profile.login}'s GitHub avatar`}
                className="size-12 rounded-full border-2 border-white object-cover shadow-lg"
                width={48}
                height={48}
              />
            ) : (
              <span className="grid size-12 place-items-center rounded-full border-2 border-white bg-slate-900/80 text-xs font-bold text-white shadow-lg">
                {coder.ghUsername.slice(0, 2).toUpperCase()}
              </span>
            );

            return (
              <span
                key={coder.ghUsername}
                title={`${profile?.name || coder.ghUsername} · ${coder.role} · ${coder.points} points`}
                className="absolute z-10 flex -translate-x-1/2 flex-col items-center"
                style={{ left: `${placement.left}%`, top: `${placement.top}%` }}
              >
                {avatar}
                <span className="mt-1 flex w-28 flex-col items-center text-center text-[10px] leading-tight text-white drop-shadow-[0_1px_2px_rgba(0,0,0,0.9)]">
                  <span className="max-w-full truncate font-bold">
                    {profile?.login || coder.ghUsername}
                  </span>
                  <span className="whitespace-nowrap">{coder.role} · {coder.points} pts</span>
                </span>
              </span>
            );
          })}
        </div>
      </div>
    </Modal>
  );
}
