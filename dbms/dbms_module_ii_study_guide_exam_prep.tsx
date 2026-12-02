import React, { useState, useMemo } from 'react';
import {
  BookOpen,
  FileText,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  Search,
  Sun,
  Moon,
  Calculator,
  Layers,
  GraduationCap,
  AlertTriangle,
  Database,
  GitBranch,
  Menu,
  X,
  Eye,
  EyeOff,
  Award,
  ArrowRight,
  Play,
  RotateCcw,
  Lightbulb,
  CheckSquare,
  Sparkles,
  Bookmark
} from 'lucide-react';

// ============================================================================
// VISUAL SVG DIAGRAMS (Inline SVGs for ER, EER, Traps, & Normal Forms)
// ============================================================================

const ChenSymbolsSVG = ({ dark }) => {
  const stroke = dark ? '#cbd5e1' : '#334155';
  const fill = dark ? '#1e293b' : '#f1f5f9';
  const accent = dark ? '#f87171' : '#dc2626';
  const accentFill = dark ? '#451a1a' : '#fef2f2';
  const text = dark ? '#f8fafc' : '#0f172a';

  return (
    <svg viewBox="0 0 680 120" className="w-full h-auto max-w-2xl mx-auto my-3">
      {/* Strong Entity */}
      <rect x="10" y="25" width="110" height="44" rx="2" fill={fill} stroke={stroke} strokeWidth="2" />
      <text x="65" y="52" textAnchor="middle" fill={text} fontSize="13" fontWeight="600">Entity Set</text>
      <text x="65" y="92" textAnchor="middle" fill={stroke} fontSize="11">Rectangle</text>

      {/* Weak Entity */}
      <rect x="145" y="25" width="110" height="44" rx="2" fill={fill} stroke={stroke} strokeWidth="2" />
      <rect x="150" y="30" width="100" height="34" rx="1" fill="none" stroke={stroke} strokeWidth="1.5" />
      <text x="200" y="52" textAnchor="middle" fill={text} fontSize="12" fontWeight="600">Weak Entity</text>
      <text x="200" y="92" textAnchor="middle" fill={stroke} fontSize="11">Double Rect.</text>

      {/* Attribute */}
      <ellipse cx="330" cy="47" rx="52" ry="24" fill={fill} stroke={stroke} strokeWidth="2" />
      <text x="330" y="52" textAnchor="middle" fill={text} fontSize="12" fontWeight="600">Attribute</text>
      <text x="330" y="92" textAnchor="middle" fill={stroke} fontSize="11">Ellipse</text>

      {/* Relationship */}
      <polygon points="465,18 525,47 465,76 405,47" fill={accentFill} stroke={accent} strokeWidth="2" />
      <text x="465" y="51" textAnchor="middle" fill={text} fontSize="12" fontWeight="600">Relates</text>
      <text x="465" y="96" textAnchor="middle" fill={stroke} fontSize="11">Diamond</text>

      {/* Identifying Relationship */}
      <polygon points="605,15 668,47 605,79 542,47" fill={accentFill} stroke={accent} strokeWidth="2" />
      <polygon points="605,21 658,47 605,73 552,47" fill="none" stroke={accent} strokeWidth="1.5" />
      <text x="605" y="51" textAnchor="middle" fill={text} fontSize="11" fontWeight="600">Ident. Rel.</text>
      <text x="605" y="96" textAnchor="middle" fill={stroke} fontSize="11">Double Diamond</text>
    </svg>
  );
};

const WeakEntitySVG = ({ dark }) => {
  const stroke = dark ? '#cbd5e1' : '#334155';
  const fill = dark ? '#1e293b' : '#f1f5f9';
  const accent = dark ? '#f87171' : '#dc2626';
  const accentFill = dark ? '#451a1a' : '#fef2f2';
  const text = dark ? '#f8fafc' : '#0f172a';

  return (
    <svg viewBox="0 0 600 110" className="w-full h-auto max-w-xl mx-auto my-3">
      {/* Owner Entity */}
      <rect x="20" y="30" width="120" height="46" fill={fill} stroke={stroke} strokeWidth="2" />
      <text x="80" y="58" textAnchor="middle" fill={text} fontSize="14" fontWeight="600">Course</text>

      {/* Single Line (Partial) */}
      <line x1="140" y1="53" x2="230" y2="53" stroke={stroke} strokeWidth="2" />
      <text x="185" y="44" textAnchor="middle" fill={text} fontSize="13" fontWeight="700">1</text>

      {/* Identifying Relationship */}
      <polygon points="300,15 370,53 300,91 230,53" fill={accentFill} stroke={accent} strokeWidth="2" />
      <polygon points="300,22 360,53 300,84 240,53" fill="none" stroke={accent} strokeWidth="1.5" />
      <text x="300" y="57" textAnchor="middle" fill={text} fontSize="12" fontWeight="600">sec_course</text>

      {/* Double Line (Total Participation) */}
      <line x1="370" y1="49" x2="460" y2="49" stroke={stroke} strokeWidth="2" />
      <line x1="370" y1="57" x2="460" y2="57" stroke={stroke} strokeWidth="2" />
      <text x="415" y="42" textAnchor="middle" fill={text} fontSize="13" fontWeight="700">N</text>

      {/* Weak Entity */}
      <rect x="460" y="30" width="120" height="46" fill={fill} stroke={stroke} strokeWidth="2" />
      <rect x="465" y="35" width="110" height="36" fill="none" stroke={stroke} strokeWidth="1.5" />
      <text x="520" y="58" textAnchor="middle" fill={text} fontSize="14" fontWeight="600">Section</text>
    </svg>
  );
};

const ISAAggregationSVG = ({ dark }) => {
  const stroke = dark ? '#cbd5e1' : '#334155';
  const fill = dark ? '#1e293b' : '#f1f5f9';
  const accent = dark ? '#f87171' : '#dc2626';
  const accentFill = dark ? '#451a1a' : '#fef2f2';
  const blue = dark ? '#38bdf8' : '#0284c7';
  const text = dark ? '#f8fafc' : '#0f172a';

  return (
    <svg viewBox="0 0 680 190" className="w-full h-auto max-w-2xl mx-auto my-3">
      {/* Left Side: ISA Hierarchy */}
      <text x="150" y="18" textAnchor="middle" fill={stroke} fontSize="12" fontWeight="700">ISA Specialization</text>
      <rect x="100" y="28" width="100" height="36" fill={fill} stroke={stroke} strokeWidth="2" />
      <text x="150" y="51" textAnchor="middle" fill={text} fontSize="13" fontWeight="600">Person</text>
      <line x1="150" y1="64" x2="150" y2="82" stroke={stroke} strokeWidth="2" />
      <polygon points="150,82 122,122 178,122" fill={accentFill} stroke={accent} strokeWidth="2" />
      <text x="150" y="113" textAnchor="middle" fill={text} fontSize="12" fontWeight="700">ISA</text>
      <polyline points="128,112 75,112 75,142" fill="none" stroke={stroke} strokeWidth="2" />
      <polyline points="172,112 225,112 225,142" fill="none" stroke={stroke} strokeWidth="2" />
      <rect x="25" y="142" width="100" height="36" fill={fill} stroke={stroke} strokeWidth="2" />
      <text x="75" y="165" textAnchor="middle" fill={text} fontSize="13" fontWeight="600">Student</text>
      <rect x="175" y="142" width="100" height="36" fill={fill} stroke={stroke} strokeWidth="2" />
      <text x="225" y="165" textAnchor="middle" fill={text} fontSize="13" fontWeight="600">Employee</text>

      {/* Divider */}
      <line x1="315" y1="15" x2="315" y2="180" stroke={stroke} strokeWidth="1" strokeDasharray="4,4" opacity="0.4" />

      {/* Right Side: Aggregation */}
      <text x="500" y="18" textAnchor="middle" fill={stroke} fontSize="12" fontWeight="700">Aggregation</text>
      <polygon points="485,28 530,52 485,76 440,52" fill={accentFill} stroke={accent} strokeWidth="2" />
      <text x="485" y="56" textAnchor="middle" fill={text} fontSize="11" fontWeight="600">guides</text>
      <line x1="530" y1="52" x2="565" y2="52" stroke={stroke} strokeWidth="2" />
      <rect x="565" y="34" width="95" height="36" fill={fill} stroke={stroke} strokeWidth="2" />
      <text x="612" y="57" textAnchor="middle" fill={text} fontSize="12" fontWeight="600">Instructor</text>

      <line x1="485" y1="76" x2="485" y2="104" stroke={stroke} strokeWidth="2" />
      {/* Dashed Aggregation Box */}
      <rect x="340" y="104" width="320" height="76" rx="8" fill="none" stroke={blue} strokeWidth="2" strokeDasharray="6,4" />
      <rect x="355" y="124" width="82" height="36" fill={fill} stroke={stroke} strokeWidth="2" />
      <text x="396" y="147" textAnchor="middle" fill={text} fontSize="12" fontWeight="600">Student</text>
      <line x1="437" y1="142" x2="455" y2="142" stroke={stroke} strokeWidth="2" />
      <polygon points="498,116 541,142 498,168 455,142" fill={accentFill} stroke={accent} strokeWidth="2" />
      <text x="498" y="146" textAnchor="middle" fill={text} fontSize="11" fontWeight="600">works_on</text>
      <line x1="541" y1="142" x2="562" y2="142" stroke={stroke} strokeWidth="2" />
      <rect x="562" y="124" width="84" height="36" fill={fill} stroke={stroke} strokeWidth="2" />
      <text x="604" y="147" textAnchor="middle" fill={text} fontSize="12" fontWeight="600">Project</text>
    </svg>
  );
};

const TrapsSVG = ({ dark }) => {
  const stroke = dark ? '#cbd5e1' : '#334155';
  const fill = dark ? '#1e293b' : '#f1f5f9';
  const accent = dark ? '#f87171' : '#dc2626';
  const green = dark ? '#4ade80' : '#16a34a';
  const text = dark ? '#f8fafc' : '#0f172a';

  return (
    <svg viewBox="0 0 680 185" className="w-full h-auto max-w-2xl mx-auto my-3">
      {/* Fan Trap */}
      <text x="165" y="18" textAnchor="middle" fill={accent} fontSize="12" fontWeight="700">Fan Trap (Ambiguous 1:N Fan-out)</text>
      <rect x="15" y="75" width="85" height="36" fill={fill} stroke={stroke} strokeWidth="2" />
      <text x="57" y="98" textAnchor="middle" fill={text} fontSize="12" fontWeight="600">Division</text>
      <line x1="100" y1="85" x2="145" y2="55" stroke={stroke} strokeWidth="2" />
      <line x1="100" y1="101" x2="145" y2="130" stroke={stroke} strokeWidth="2" />
      <text x="115" y="64" fill={text} fontSize="10" fontWeight="700">1:N</text>
      <text x="115" y="128" fill={text} fontSize="10" fontWeight="700">1:N</text>

      <rect x="145" y="38" width="80" height="32" fill={fill} stroke={stroke} strokeWidth="2" />
      <text x="185" y="58" textAnchor="middle" fill={text} fontSize="11" fontWeight="600">Dept</text>
      <rect x="145" y="114" width="80" height="32" fill={fill} stroke={stroke} strokeWidth="2" />
      <text x="185" y="134" textAnchor="middle" fill={text} fontSize="11" fontWeight="600">Staff</text>

      <path d="M 225 54 Q 260 93 225 130" fill="none" stroke={green} strokeWidth="2" strokeDasharray="4,3" />
      <text x="275" y="96" textAnchor="middle" fill={green} fontSize="10" fontWeight="700">Fix: Direct</text>
      <text x="275" y="109" textAnchor="middle" fill={green} fontSize="10" fontWeight="700">Dept→Staff</text>

      {/* Divider */}
      <line x1="335" y1="15" x2="335" y2="175" stroke={stroke} strokeWidth="1" strokeDasharray="4,4" opacity="0.4" />

      {/* Chasm Trap */}
      <text x="510" y="18" textAnchor="middle" fill={accent} fontSize="12" fontWeight="700">Chasm Trap (Broken Optional Path)</text>
      <rect x="355" y="105" width="82" height="36" fill={fill} stroke={stroke} strokeWidth="2" />
      <text x="396" y="128" textAnchor="middle" fill={text} fontSize="12" fontWeight="600">Branch</text>

      <line x1="437" y1="123" x2="475" y2="123" stroke={stroke} strokeWidth="2" />
      <text x="456" y="116" textAnchor="middle" fill={accent} fontSize="10" fontWeight="700">0..N</text>

      <rect x="475" y="105" width="76" height="36" fill={fill} stroke={accent} strokeWidth="2" strokeDasharray="3,2" />
      <text x="513" y="122" textAnchor="middle" fill={text} fontSize="11" fontWeight="600">Staff</text>
      <text x="513" y="135" textAnchor="middle" fill={accent} fontSize="9">(Optional)</text>

      <line x1="551" y1="123" x2="585" y2="123" stroke={stroke} strokeWidth="2" />
      <text x="568" y="116" textAnchor="middle" fill={text} fontSize="10" fontWeight="700">1:N</text>

      <rect x="585" y="105" width="82" height="36" fill={fill} stroke={stroke} strokeWidth="2" />
      <text x="626" y="128" textAnchor="middle" fill={text} fontSize="12" fontWeight="600">Property</text>

      <path d="M 396 105 Q 510 38 626 105" fill="none" stroke={green} strokeWidth="2" strokeDasharray="5,3" />
      <text x="511" y="64" textAnchor="middle" fill={green} fontSize="10" fontWeight="700">Fix: Direct Branch 1:N Property</text>
    </svg>
  );
};

const NormalFormsLadderSVG = ({ dark }) => {
  const text = dark ? '#f8fafc' : '#0f172a';
  const stroke = dark ? '#475569' : '#94a3b8';

  return (
    <svg viewBox="0 0 640 215" className="w-full h-auto max-w-2xl mx-auto my-3">
      <rect x="10" y="8" width="620" height="200" rx="14" fill={dark ? '#1e293b' : '#f1f5f9'} stroke={stroke} strokeWidth="1.5" />
      <text x="26" y="29" fill={text} fontSize="12" fontWeight="700">1NF — Atomic Attributes (No repeating groups / lists in cells)</text>

      <rect x="35" y="40" width="570" height="156" rx="12" fill={dark ? '#172554' : '#dbeafe'} stroke={dark ? '#3b82f6' : '#60a5fa'} strokeWidth="1.5" />
      <text x="51" y="61" fill={text} fontSize="12" fontWeight="700">2NF — No Partial Dependencies (Non-prime on part of composite key)</text>

      <rect x="65" y="72" width="510" height="114" rx="10" fill={dark ? '#312e81' : '#e0e7ff'} stroke={dark ? '#6366f1' : '#818cf8'} strokeWidth="1.5" />
      <text x="81" y="93" fill={text} fontSize="12" fontWeight="700">3NF — No Transitive Dependencies (LHS Superkey OR RHS Prime)</text>

      <rect x="100" y="104" width="440" height="72" rx="8" fill={dark ? '#451a1a' : '#fee2e2'} stroke={dark ? '#ef4444' : '#f87171'} strokeWidth="1.5" />
      <text x="116" y="124" fill={text} fontSize="12" fontWeight="700">BCNF — Every non-trivial FD has a Superkey LHS (Zero FD Redundancy)</text>

      <rect x="145" y="134" width="350" height="34" rx="6" fill={dark ? '#064e3b' : '#dcfce7'} stroke={dark ? '#10b981' : '#34d399'} strokeWidth="1.5" />
      <text x="320" y="155" textAnchor="middle" fill={text} fontSize="11.5" fontWeight="700">4NF (No non-trivial MVD) ⊃ 5NF (Join Dependencies)</text>
    </svg>
  );
};

// ============================================================================
// LECTURE CONTENT DATA (Lectures 13 to 18)
// ============================================================================

const LECTURES = [
  {
    id: 'lec13',
    number: 13,
    title: 'The Entity-Relationship (ER) Model',
    subtitle: 'Conceptual Modelling, Entities, Attributes, Cardinalities & Weak Entities',
    reading: 'Silberschatz §6.1 – §6.5',
    badgeColor: 'bg-indigo-100 text-indigo-800 dark:bg-indigo-900/40 dark:text-indigo-300',
    takeaways: [
      'ER models a mini-world using three core building blocks: Entities, Attributes, and Relationships.',
      'Attributes can be simple/composite, single-valued/multivalued, or stored/derived.',
      'Mapping cardinality (1:1, 1:N, M:N) and participation (total/partial) are the primary structural constraints.',
      'Weak entity sets lack a standalone primary key; they borrow their owner’s PK + a local discriminator.',
      'Always get the conceptual ER diagram right before writing a single CREATE TABLE statement.'
    ],
    sections: [
      {
        title: '1. The Database Design Pipeline & Why Model First',
        content: [
          'Database design turns a vague, human narrative into a correct, non-redundant relational schema through 4 stages: Requirements (narrative) → Conceptual (ER diagram, DBMS-independent) → Logical (relations, keys, FDs, normalization) → Physical (files, pages, indexes).',
          'Why model before building? Tables are cheap to write but expensive to migrate once live. A poor schema causes data redundancy, update anomalies, and impossible queries. An ER diagram serves as a shared language between developers, teammates, and clients.'
        ]
      },
      {
        title: '2. Entities, Attributes & The Entity-vs-Attribute Test',
        diagram: 'chen',
        content: [
          'Entity: A distinguishable real-world object (e.g., student "Aditi, ID 22001"). An Entity Set is a collection of entities of the same type (e.g., all Students). In ER diagrams, we draw entity sets (roughly mapping to tables), not individual entities (rows).',
          'The Entity vs. Attribute Test: Ask — "Does this item have its own attributes or participate in other relationships?" If YES → make it an Entity Set (e.g., Department has building, budget, and offers courses). If NO, and it is just a single atomic value → keep it as an Attribute (e.g., gender, color).',
          'Kinds of Attributes: Simple (atomic, e.g., tot_cred) vs. Composite (decomposes into parts, e.g., name → first_name, last_name; address → street, city, pin). Single-valued (birth_date) vs. Multivalued (phone_numbers, drawn as a double ellipse). Stored (kept in DB) vs. Derived (computable from base attributes, e.g., age from birth_date, drawn as a dashed ellipse). Null (missing, unknown, or N/A).'
        ]
      },
      {
        title: '3. Keys in the ER World',
        content: [
          'Superkey: Any set of attributes that uniquely identifies an entity.',
          'Candidate Key: A minimal superkey (no proper subset is a superkey).',
          'Primary Key: The candidate key chosen to identify entities (underlined in Chen notation). Every strong entity set must have a primary key.',
          'Choosing a Good Primary Key: Must be Stable (never changes, unlike email), Minimal (as few attributes as possible), and Never Null. When no natural key is stable, introduce a system-generated Surrogate Key (e.g., student_id).'
        ]
      },
      {
        title: '4. Relationships, Degrees & Relationship Attributes',
        content: [
          'A Relationship associates two or more entities ("Aditi takes CS-101"). A Relationship Set is drawn as a diamond.',
          'Degree of a Relationship: Binary (2 participants — most common), Ternary (3 participants, e.g., supplier supplies part to project), and Recursive / Unary (an entity set related to itself with explicit role labels, e.g., employee manages employee with roles manager & subordinate; or course prereq course with roles main & prereq).',
          'Relationship Attributes: Attributes that belong to the pairing rather than either entity alone (e.g., grade on takes, or seat_no on booking). Drawn as an ellipse attached to the diamond.'
        ]
      },
      {
        title: '5. Mapping Cardinalities, Participation & (min, max) Notation',
        content: [
          'Mapping Cardinalities (for binary relationships): One-to-One (1:1, e.g., Employee manages Department), One-to-Many (1:N, e.g., Instructor advises Student — FK lives on the "many" side), Many-to-Many (M:N, e.g., Student takes Course — always becomes its own junction/associative table). Always ask requirements questions in BOTH directions!',
          'Participation Constraints: Total Participation (double line) means every entity in the set MUST participate in at least one relationship (e.g., every Loan must have a Customer). Partial Participation (single line) means participation is optional.',
          '(min, max) Notation: Labels each edge explicitly with minimum and maximum bounds. Example: Student (1,1) — advisor — (0,*) Instructor means each student has exactly 1 advisor, and each instructor advises 0 or more students.',
          'Crow’s-Foot Notation: Industry standard (dbdiagram.io, draw.io). Uses line endings: | = exactly one, o = zero, < (crow’s foot) = many. Compact because relationships are lines instead of diamonds.'
        ]
      },
      {
        title: '6. Weak Entity Sets & Discriminators',
        diagram: 'weak',
        content: [
          'A Weak Entity Set has no primary key of its own; its existence and identity depend on an Owner (strong) Entity Set. Drawn as a Double Rectangle, linked via an Identifying Relationship (Double Diamond) with Total Participation (Double Line) on the weak entity side.',
          'Discriminator (Partial Key): A set of attributes (drawn with a dashed underline) that distinguishes weak entities belonging to the SAME owner. Example: Section has discriminator (sec_id, semester, year), which is unique within a Course, but not globally.',
          'Complete Primary Key of a Weak Entity = Owner’s Primary Key + Discriminator. E.g., (course_id, sec_id, semester, year). Note: If you assign a unique surrogate UUID (section_id), it becomes a strong entity with a mandatory relationship instead.'
        ]
      }
    ],
    quickChecks: [
      {
        q: 'Should Department be modeled as an attribute of Student or as its own Entity Set?',
        a: 'If we only need a plain text name, an attribute suffices. However, if Department has its own attributes (building, budget) or participates in other relationships (offers courses, employs instructors), it MUST be an Entity Set.'
      },
      {
        q: 'How are age and email_addresses (multiple emails) drawn in Chen notation? Can email be the Primary Key?',
        a: 'age is a derived attribute (Dashed Ellipse, computed from birth_date). email_addresses is multivalued (Double Ellipse). Email CANNOT be the Primary Key because it is multivalued and mutable (can change over time); PKs must be single-valued, stable, and unique.'
      },
      {
        q: 'Why can’t sec_id ("Section 1") serve as the primary key for Section on its own?',
        a: 'Because multiple distinct courses (CS101, CS303) can each have a "Section 1". sec_id is only part of the discriminator. The complete primary key is (course_id, sec_id, semester, year) = Owner PK + Discriminator.'
      }
    ]
  },
  {
    id: 'lec14',
    number: 14,
    title: 'EER & Mapping ER to Relations',
    subtitle: 'ISA Hierarchies, Aggregation & The 7-Step Mechanical Mapping Algorithm',
    reading: 'Silberschatz §6.6 – §6.9',
    badgeColor: 'bg-blue-100 text-blue-800 dark:bg-blue-900/40 dark:text-blue-300',
    takeaways: [
      'EER adds Specialization/Generalization (ISA hierarchies with disjointness & completeness) and Aggregation.',
      'ER-to-Relational conversion follows a mechanical 7-step algorithm.',
      '1:N puts the FK on the "many" side (0 extra tables); M:N always creates a new junction table.',
      'ISA hierarchies can be mapped via Method A (Superclass+Subclasses), Method B (Subclasses only), or Method C (Single table).'
    ],
    sections: [
      {
        title: '1. Enhanced ER (EER): Specialization, Generalization & Constraints',
        diagram: 'isa',
        content: [
          'Specialization (Top-Down): Starting with a superclass (Person) and identifying subgroups with extra attributes/relationships (Student with tot_cred, Employee with salary). Generalization (Bottom-Up): Factoring common attributes of Car and Truck into superclass Vehicle. Both produce an ISA triangle pointing to the superclass.',
          'Attribute Inheritance: Every subclass inherits all attributes, relationships, and the Primary Key of its superclass, plus adds its own specific attributes.',
          'Disjointness Constraint: Disjoint (d) means an entity belongs to at most ONE subclass (e.g., Account is Savings OR Checking). Overlapping (o) means an entity may belong to MULTIPLE subclasses simultaneously (e.g., a Person who is both Student and Employee).',
          'Completeness Constraint: Total (double line) means EVERY superclass entity must belong to at least one subclass. Partial (single line) means some superclass entities belong to NO subclass. Disjointness and Completeness are independent (4 combinations).'
        ]
      },
      {
        title: '2. Aggregation',
        content: [
          'Problem: In standard ER, a relationship cannot directly participate in another relationship.',
          'Aggregation treats a relationship (together with its participating entities) as a higher-level abstract entity by drawing a dashed box around it. Example: (Student works_on Project) is boxed so Instructor can participate in a guides relationship with it.',
          'Why prefer Aggregation over a Ternary relationship? A ternary relationship forces all 3 entities to exist simultaneously. Aggregation allows a Student to work_on a Project even before an Instructor is assigned to guide them.'
        ]
      },
      {
        title: '3. The 7-Step ER → Relational Mapping Algorithm',
        content: [
          'Step 1 — Strong Entity Sets: Create one table with all simple attributes. Flatten composite attributes into simple columns (name → first_name, last_name). Entity PK becomes Table PK.',
          'Step 2 — Weak Entity Sets: Create a table with its own attributes + Owner’s PK as a Foreign Key. Table PK = (Owner PK, Discriminator).',
          'Step 3 — Multivalued Attributes: Create a separate table with columns (Owner PK [FK], attribute_value). PK = (Owner PK, attribute_value). One instructor with 3 phones = 3 rows.',
          'Step 4 — 1:1 Relationships: Either (a) Merge by putting one side’s PK as FK + relationship attributes into the OTHER table — ALWAYS choose the side with Total Participation to minimize NULLs; or (b) Create a separate table if both sides are partial.',
          'Step 5 — 1:N Relationships: NO new table! Place the "1" side’s PK as a Foreign Key (plus any relationship attributes) into the "N" (many) side’s table.',
          'Step 6 — M:N Relationships: ALWAYS create a new junction/associative table containing the PKs of both participating entities (as FKs) + relationship attributes. PK = combination of both FKs. (Never collapse M:N onto one side — that causes data loss!)',
          'Step 7 — n-ary Relationships & Aggregation: Degree ≥ 3 gets its own table with PKs of all participants + relationship attributes. For Aggregation, treat the aggregated relationship’s table as the participating entity and reference its primary key as an FK.'
        ]
      },
      {
        title: '4. Mapping ISA Hierarchies (Methods A, B, and C)',
        code: `-- Method A (Superclass + Subclass tables — works for ALL cases, safest)
CREATE TABLE person   (id TEXT PRIMARY KEY, name TEXT);
CREATE TABLE student  (id TEXT PRIMARY KEY REFERENCES person(id), tot_cred INT);
CREATE TABLE employee (id TEXT PRIMARY KEY REFERENCES person(id), salary NUMERIC);

-- Method B (Only Subclass tables — ONLY for Disjoint + Total)
-- Superclass attributes duplicated in each subclass table (NO person table).

-- Method C (Single Table — few subclass attrs, introduces NULLs)
CREATE TABLE person (
  id TEXT PRIMARY KEY, name TEXT,
  ptype TEXT CHECK (ptype IN ('student', 'employee')),
  tot_cred INT,    -- NULL for employees
  salary NUMERIC   -- NULL for students
);`,
        content: [
          'Heuristics: Use Method A for Overlapping or Partial hierarchies (or when unsure — never loses info or duplicates data, costs a JOIN). Use Method B ONLY when Disjoint + Total and subclasses are queried separately. Use Method C when subclasses differ by only 1–2 columns and the hierarchy is shallow.'
        ]
      }
    ],
    quickChecks: [
      {
        q: 'If Employee has subclasses Salaried and Hourly, and every employee must be in exactly one, what constraints apply?',
        a: 'Disjoint (d) and Total completeness → annotated as (d, total).'
      },
      {
        q: 'In a 1:N relationship (Department has many Employees), how many additional tables are created for the relationship?',
        a: '0 additional tables! Only 2 tables total (Department and Employee). Place dept_id as an FK in the Employee ("many") table.'
      },
      {
        q: 'Why is Method B (only subclass tables) inappropriate for an overlapping ISA hierarchy (Person → Student, Employee)?',
        a: 'Method B duplicates superclass attributes (name, address) into both tables. If a Person is both a Student and an Employee, their basic info is stored twice, causing data redundancy and update anomalies. Method A avoids this.'
      }
    ]
  },
  {
    id: 'lec15',
    number: 15,
    title: 'Design Case Study & Classic Pitfalls',
    subtitle: 'BookNest Walkthrough, Fan & Chasm Traps, Keys, Nullability & Heuristics',
    reading: 'Connolly & Begg (Connection Traps); Silberschatz §6',
    badgeColor: 'bg-teal-100 text-teal-800 dark:bg-teal-900/40 dark:text-teal-300',
    takeaways: [
      'Design is iterative judgement (2–3 passes): Requirements → Entities → Relationships → ER → Map → Validate with Queries → Iterate.',
      'The Title vs. Copy insight generalizes to any domain: separate the abstract template from the physical instance.',
      'When a pair (member_id, copy_id) can repeat over time, promote the relationship to a first-class entity with its own surrogate PK (loan_id).',
      'Watch for Connection Traps: Fan Traps (ambiguous 1:N fan-out) and Chasm Traps (broken optional paths).'
    ],
    sections: [
      {
        title: '1. BookNest Case Study: Key Modelling Insights',
        content: [
          'Abstract vs. Physical (Title vs. Copy): A Title is the abstract book (ISBN, name, price, section). A Copy is a specific physical object on the shelf (copy_id/barcode, condition). Borrowing and purchasing act on a Copy; reviewing acts on a Title. A "copy-less" design (just stock_count on Title) works for e-books, not physical rentals.',
          'Repeating Pairs → First-Class Entity: Can a member borrow the same copy twice over time? YES. Therefore (member_id, copy_id) is NOT unique! We promote borrow to a strong entity loan(loan_id PK, member_id FK, copy_id FK, borrow_date, due_date, return_date, fine).',
          'Modelling Time & History: Store price_paid on purchase (not just price on title) because title prices change over time. Use return_date IS NULL to represent an active loan.'
        ]
      },
      {
        title: '2. Connection Traps: Fan Trap vs. Chasm Trap',
        diagram: 'traps',
        content: [
          'Fan Trap: Occurs when two 1:N relationships fan out from the same central entity (e.g., Division 1:N Dept and Division 1:N Staff), creating an ambiguous join path when asking "which Dept does Staff X belong to?". Fix: Add the missing direct relationship (Dept 1:N Staff).',
          'Chasm Trap: Occurs when a path exists between entities, but partial participation (optionality) breaks the chain, making some entity instances unreachable in queries (e.g., Branch 1:N (optional) Staff 1:N Property — a property with no assigned staff disappears from Branch queries). Fix: Add a direct relationship (Branch 1:N Property).',
          'How to Detect Traps: Write down every mandatory business query the system must answer and trace the join path across the ER diagram.'
        ]
      },
      {
        title: '3. Other Classic Design Pitfalls & Best Practices',
        content: [
          'Pitfall — Redundancy & Anomalies ("One Big Table"): Repeating member_name on every loan row causes Update, Insertion, and Deletion anomalies.',
          'Pitfall — Over- vs. Under-normalizing: Under-normalizing leaves anomalies; over-normalizing forces 6-way joins for basic queries. Normalize first; denormalize deliberately later if needed.',
          'Pitfall — Bad Keys: Using mutable natural keys (email, phone) causes cascading updates. Best practice: Surrogate PK + UNIQUE constraint on the natural key.',
          'Pitfall — Nullable Everything: Marking columns/FKs NULL "just in case" weakens integrity, forces 3-valued SQL logic, and hides missing subclasses/tables. Use NOT NULL by default; NULL FK is legitimate ONLY when a relationship is genuinely optional (e.g., return_date or CEO’s manager_id).',
          'Lookup Tables vs. CHECK Constraints: Small fixed set that rarely changes (e.g., member category Student/Staff) → Attribute + CHECK constraint. Growing list or needs extra attributes (e.g., membership tiers with fees) → Lookup table with FK.'
        ]
      }
    ],
    quickChecks: [
      {
        q: 'What is the fundamental difference between a Fan Trap and a Chasm Trap?',
        a: 'A Fan Trap is caused by two 1:N relationships fanning out from a central entity (causing ambiguous joins). A Chasm Trap is caused by partial/optional participation breaking a path (causing missing rows / unreachable entities). Both are fixed by adding a direct relationship.'
      },
      {
        q: 'When is a NULL foreign key legitimate in a relational schema?',
        a: 'Only when the underlying real-world relationship is genuinely optional (partial participation), such as manager_id for a top-level CEO who has no manager, or return_date for a book still checked out.'
      }
    ]
  },
  {
    id: 'lec16',
    number: 16,
    title: 'Functional Dependencies (FDs)',
    subtitle: 'Armstrong’s Axioms, Attribute Closure, Candidate Keys & Minimal Cover',
    reading: 'Silberschatz §7.4',
    badgeColor: 'bg-violet-100 text-violet-800 dark:bg-violet-900/40 dark:text-violet-300',
    takeaways: [
      'An FD X → Y means whenever two tuples agree on X, they MUST agree on Y across ALL legal instances.',
      'Armstrong’s Axioms (Reflexivity, Augmentation, Transitivity) are sound and complete.',
      'Attribute Closure X⁺ runs in polynomial time and answers FD implication, superkeys, candidate keys, and minimal cover.',
      'A Minimal (Canonical) Cover Fc has single-attribute RHS, no extraneous LHS attributes, and no redundant FDs (not unique!).'
    ],
    sections: [
      {
        title: '1. Formal Definition & Real-World Semantics',
        content: [
          'A Functional Dependency X → Y ("X functionally determines Y"; X is the determinant, Y is the dependent) holds on schema R iff for ALL legal instances r(R) and any two tuples t₁, t₂ ∈ r: if t₁[X] = t₂[X], then t₁[Y] = t₂[Y].',
          'Crucial Warning: You CANNOT infer FDs from a single sample table snapshot (a snapshot can only DISPROVE an FD, never prove it). FDs come from domain knowledge and business requirements.',
          'Trivial FD: Y ⊆ X (always true, e.g., {id, name} → name). Non-trivial: Y ⊈ X. Completely non-trivial: X ∩ Y = ∅.'
        ]
      },
      {
        title: '2. Armstrong’s Axioms & Derived Inference Rules',
        content: [
          'Sound (only derive true FDs) & Complete (derive ALL true FDs in F⁺):',
          '1. Reflexivity: If Y ⊆ X, then X → Y.',
          '2. Augmentation: If X → Y, then XZ → YZ (for any Z).',
          '3. Transitivity: If X → Y and Y → Z, then X → Z.',
          'Derived Rules (Shortcuts): Union (X → Y and X → Z ⟹ X → YZ); Decomposition (X → YZ ⟹ X → Y and X → Z); Pseudotransitivity (X → Y and WY → Z ⟹ WX → Z).'
        ]
      },
      {
        title: '3. Attribute Closure (X⁺) & Finding Candidate Keys',
        content: [
          'Algorithm for X⁺: Set result := X. Repeat until no change: for each FD A → B in F, if A ⊆ result, set result := result ∪ B. Return result.',
          'Power of X⁺: (1) Is X → Y implied by F? ⟺ Y ⊆ X⁺. (2) Is X a superkey? ⟺ X⁺ = all attributes of R.',
          'Strategy to Find ALL Candidate Keys: Partition attributes into 3 groups: (a) Must-include (appear ONLY on LHS of FDs, or in NO FD) — MUST be in every candidate key; (b) Never-include (appear ONLY on RHS of FDs) — NEVER in any candidate key; (c) Maybe (appear on both LHS and RHS). Compute (Must-include)⁺; if not full, minimally add combinations of "Maybe" attributes until closure equals R and check minimality.',
          'Prime Attribute: Appears in AT LEAST ONE candidate key. Non-Prime Attribute: Appears in NO candidate key.'
        ]
      },
      {
        title: '4. Equivalence of FD Sets & Canonical (Minimal) Cover (Fc)',
        content: [
          'Equivalence: F and G are equivalent (F⁺ = G⁺) iff F covers G (every FD in G is implied by F) AND G covers F.',
          'Minimal Cover Fc (3-Step Algorithm — apply in order!):',
          'Step 1 (Split RHS): Rewrite every X → YZ as singleton-RHS FDs X → Y and X → Z.',
          'Step 2 (Remove Extraneous LHS Attributes): For each FD X → A and each attribute b ∈ X, compute (X − {b})⁺ under the CURRENT F. If A ∈ (X − {b})⁺, then b is extraneous — drop b from X.',
          'Step 3 (Remove Redundant FDs): For each remaining FD f : X → A, compute X⁺ under (F − {f}). If A ∈ X⁺, then f is redundant — delete f.',
          'Note: Minimal cover is NOT unique! Testing FDs or attributes in a different order can yield different, equally valid minimal covers.'
        ]
      }
    ],
    quickChecks: [
      {
        q: 'If a table currently has 100 rows and all values in column A are distinct, does A → B hold?',
        a: 'No! An FD is a schema-level constraint across ALL possible legal instances, not an accidental property of a current snapshot.'
      },
      {
        q: 'Prove the Union Rule (X → Y, X → Z ⟹ X → YZ) using ONLY Armstrong’s Axioms.',
        a: '1. Given X → Y, augment with X: XX → XY ⟹ X → XY. 2. Given X → Z, augment with Y: XY → YZ. 3. By Transitivity on X → XY and XY → YZ, we get X → YZ.'
      },
      {
        q: 'Is the minimal cover Fc of an FD set F always unique?',
        a: 'No! Different orders of checking extraneous LHS attributes or redundant FDs can produce different valid minimal covers.'
      }
    ]
  },
  {
    id: 'lec17',
    number: 17,
    title: 'Normal Forms (1NF – 3NF)',
    subtitle: 'Anomalies, Partial/Transitive Dependencies, 3NF Synthesis, Lossless Join & Dep. Preservation',
    reading: 'Silberschatz §7.1 – §7.3, §7.5',
    badgeColor: 'bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-300',
    takeaways: [
      'All three modification anomalies (Update, Insertion, Deletion) stem from storing multiple facts in one table where a non-key attribute depends on a non-key determinant.',
      '1NF = Atomic values; 2NF = No partial dependency (auto-satisfied for single-attribute keys); 3NF = No transitive dependency (every non-trivial FD X → A has X superkey OR A prime).',
      'The 3NF Synthesis Algorithm ALWAYS guarantees 3NF + Lossless Join + Dependency Preservation.',
      'Lossless Join (mandatory) and Dependency Preservation (highly desirable) are orthogonal properties.'
    ],
    sections: [
      {
        title: '1. The Three Modification Anomalies',
        content: [
          'Example unnormalized table: inst_dept(id, name, dept, building, budget) where dept → building, budget.',
          'Update Anomaly: Changing CS’s budget requires updating every CS instructor row; missing one creates contradictory data.',
          'Insertion Anomaly: Cannot add a new Math department with no instructors yet, because id (the PK) cannot be NULL.',
          'Deletion Anomaly: Deleting the only Physics instructor (ID 201) permanently erases the fact that Physics is in Watson with budget 70000.'
        ]
      },
      {
        title: '2. 1NF, 2NF, and 3NF Definitions',
        diagram: 'nf',
        content: [
          '1NF (First Normal Form): Every cell holds a single atomic value — no repeating groups, comma-separated lists, or nested tables.',
          '2NF (Second Normal Form): In 1NF AND no partial dependency of a non-prime attribute on a proper subset of any candidate key. (Note: If all candidate keys are single attributes, the relation is AUTOMATICALLY in 2NF!)',
          '3NF (Third Normal Form): In 2NF AND no transitive dependency of a non-prime attribute on a candidate key (i.e., Key → Non-Prime → Non-Prime).',
          'Formal 3NF Definition (Memorize for Exams!): For every non-trivial FD X → A in F⁺, at least one holds: (1) X is a superkey, OR (2) A is a prime attribute (part of some candidate key). Condition (2) is the "3NF escape hatch".'
        ]
      },
      {
        title: '3. The 3NF Synthesis Algorithm (4 Steps)',
        content: [
          'Guarantees: 3NF + Lossless Join + Dependency Preservation.',
          'Step 1: Compute a minimal cover Fc of F.',
          'Step 2: Combine FDs in Fc with the same LHS X (X → A₁, X → A₂, ...) into a relation schema (X ∪ A₁ ∪ A₂ ...).',
          'Step 3: Check if ANY created relation contains a candidate key of the original R. If NOT, add one extra relation consisting of a candidate key of R (this step guarantees Lossless Join!).',
          'Step 4: Remove any relation that is a subset of another relation.'
        ]
      },
      {
        title: '4. Lossless Join & Dependency Preservation',
        content: [
          'Lossless-Join Decomposition (Mandatory!): Rejoining decomposed tables yields EXACTLY the original table (no spurious rows). Binary Test for R → (R₁, R₂): Lossless iff (R₁ ∩ R₂) → R₁ OR (R₁ ∩ R₂) → R₂ is in F⁺ (i.e., the common attributes form a superkey of at least one piece).',
          'Dependency Preservation (Desirable): Every FD in F can be checked on a SINGLE table without costly joins. Formally: (F₁ ∪ F₂ ∪ ... ∪ Fₖ)⁺ = F⁺, where Fᵢ is the projection of F⁺ onto Rᵢ.',
          'Orthogonality: A decomposition can be dependency-preserving yet LOSSY! Example: R(A,B,C) with F = {A → B, C → B} split into R₁(A,B) and R₂(B,C) preserves both FDs, but R₁ ∩ R₂ = {B} is a key for neither → Lossy!'
        ]
      }
    ],
    quickChecks: [
      {
        q: 'R(A,B,C) has candidate key A and FDs A → B, B → C (C non-prime). Is R in 2NF? Is R in 3NF?',
        a: 'In 2NF? YES (key A is a single attribute, so partial dependency is impossible). In 3NF? NO (B → C is a transitive dependency; B is not a superkey and C is not prime).'
      },
      {
        q: 'Why does Step 3 of 3NF Synthesis add a candidate key relation if none exists?',
        a: 'To guarantee the Lossless-Join property! Step 2 preserves all FDs, but without a relation holding a candidate key of R, joining the pieces back could lose structural links and create spurious tuples.'
      }
    ]
  },
  {
    id: 'lec18',
    number: 18,
    title: 'BCNF & Higher Normal Forms (4NF / 5NF)',
    subtitle: 'BCNF Decomposition, The Fundamental Trade-off, MVDs, 4NF & Denormalization',
    reading: 'Silberschatz §7.6 – §7.7',
    badgeColor: 'bg-rose-100 text-rose-800 dark:bg-rose-900/40 dark:text-rose-300',
    takeaways: [
      'BCNF closes 3NF’s escape hatch: for every non-trivial FD X → Y, X MUST be a superkey.',
      'A relation can be in 3NF but NOT BCNF ONLY when it has overlapping composite candidate keys and an FD into a prime attribute.',
      'BCNF decomposition is ALWAYS lossless, but may sacrifice Dependency Preservation (the fundamental trade-off).',
      '4NF removes cross-product redundancy from Multivalued Dependencies (MVDs: X ↠ Y) that BCNF cannot detect.'
    ],
    sections: [
      {
        title: '1. Boyce-Codd Normal Form (BCNF) & The Gap with 3NF',
        content: [
          'BCNF Definition: For EVERY non-trivial FD X → Y in F⁺, X MUST be a superkey. Zero FD-expressible redundancy.',
          'When does 3NF ≠ BCNF? ONLY when there are overlapping composite candidate keys AND an FD X → A where A is prime but X is NOT a superkey. If all candidate keys are single attributes or non-overlapping, then 3NF automatically implies BCNF.',
          'Classic Example 1: teach(student, course, instructor) with {instructor → course; (student, course) → instructor}. Candidate keys: (student, course) and (student, instructor). 3NF holds (course is prime), but instructor → course violates BCNF (instructor is not a superkey).',
          'Classic Example 2: address(street, city, zip) with {zip → city; (street, city) → zip}. Keys: (street, city) and (street, zip). 3NF holds, BCNF fails on zip → city.'
        ]
      },
      {
        title: '2. BCNF Decomposition Algorithm & The Fundamental Trade-off',
        content: [
          'Algorithm: While some relation R has a BCNF-violating FD X → Y (X not a superkey): replace R with R₁ = X⁺ (or X ∪ Y) and R₂ = X ∪ (R − X⁺). Repeat until all relations are in BCNF. (Remember to check projected FDs from F⁺ on decomposed tables!)',
          'Lossless Guarantee: ALWAYS lossless because R₁ ∩ R₂ = X, and X → R₁ holds.',
          'The Fundamental Trade-off: You CANNOT always achieve BCNF + Lossless Join + Dependency Preservation simultaneously. Decomposing teach on instructor → course gives R₁(instructor, course) and R₂(instructor, student) — lossless and BCNF, but (student, course) → instructor now spans both tables (dependency lost!).',
          'Practical Rule: Aim for BCNF; fall back to 3NF if BCNF breaks a crucial business rule dependency that must be enforced cheaply on writes without multi-table joins.'
        ]
      },
      {
        title: '3. Multivalued Dependencies (MVDs), 4NF & 5NF',
        content: [
          'Beyond FDs: Consider person(name, phone, skill) where a person has multiple phones and multiple skills independently. Every phone pairs with every skill (Cartesian product redundancy!), yet the only key is (name, phone, skill) and there are NO non-trivial FDs — so it satisfies BCNF!',
          'MVD (X ↠ Y): "X multidetermines Y" — for a given X, the set of Y values is independent of the remaining attributes (R − X − Y). Here: name ↠ phone and name ↠ skill. Every FD is an MVD, not vice versa.',
          'Fourth Normal Form (4NF): For every non-trivial MVD X ↠ Y, X is a superkey. Fix: Split into person_phone(name, phone) and person_skill(name, skill). In ER modelling, simply model independent M:N relationships separately.',
          '5NF (Project-Join Normal Form): Handles rare Join Dependencies (reconstructible only by joining 3+ projections).'
        ]
      },
      {
        title: '4. Conscious Denormalization (OLTP vs. OLAP)',
        content: [
          'Denormalization is a deliberate, measured performance optimization for read-heavy dashboards or OLAP Data Warehouses (star schemas: fact + dimension tables) — NEVER a design shortcut.',
          'Safe Rules: (1) Normalize to 3NF/BCNF first; (2) Document every denormalization; (3) Keep redundant copies derivable and guard consistency via triggers or application logic.'
        ]
      }
    ],
    quickChecks: [
      {
        q: 'True or False: The BCNF decomposition algorithm always guarantees both lossless join and dependency preservation.',
        a: 'FALSE! It always guarantees a lossless join, but may fail to preserve dependencies (e.g., teach or address). 3NF synthesis guarantees both.'
      },
      {
        q: 'Why does person(name, phone, skill) satisfy BCNF yet violate 4NF?',
        a: 'Because there are no non-trivial FDs (the sole candidate key is all 3 attributes), so BCNF holds trivially. However, the independent MVDs (name ↠ phone, name ↠ skill) have non-superkey LHS "name", violating 4NF.'
      }
    ]
  }
];

// ============================================================================
// END-SEM WRITTEN EXAM QUESTION BANK (Non-MCQ, Subjective & Problem-Solving)
// ============================================================================

const EXAM_QUESTIONS = [
  {
    id: 'q1',
    lecture: 'Lecture 13 & 14',
    category: 'ER / EER Modelling & Mapping',
    marks: 10,
    difficulty: 'Exam Favorite',
    question:
      'Design a conceptual ER diagram (clearly specifying entities, attributes, primary keys, discriminators, cardinalities, and participation constraints) and then map it into a complete relational schema (with PKs and FKs) for a University Library System:\n• The library stores Books (ISBN, title, publisher, year) written by one or more Authors (author_id, name).\n• The library may own multiple physical Copies of each Book, identified by a copy number (copy_no) unique only within that Book, along with a condition attribute.\n• Members (member_id, name, multiple phone_numbers) can borrow physical copies. A member can borrow the same copy multiple times over different dates. Record borrow_date, due_date, and return_date.',
    hints: [
      'Distinguish Book (abstract title) from Copy (weak entity owned by Book).',
      'Handle multiple phone_numbers as a multivalued attribute → separate table (Step 3).',
      'Recognize that (member_id, copy) repeats over time → promote Loan to an entity with surrogate loan_id PK (or include borrow_date in PK).'
    ],
    solution: `### Part A: ER Modelling Decisions
1. **Strong Entity Sets**:
   - \`Book\` (**ISBN** [PK], title, publisher, year)
   - \`Author\` (**author_id** [PK], name)
   - \`Member\` (**member_id** [PK], name, {phone_numbers} [Multivalued - Double Ellipse])
   - \`Loan\` (**loan_id** [PK], borrow_date, due_date, return_date) — *Promoted to a strong entity because a member can borrow the same copy multiple times over time.*
2. **Weak Entity Set**:
   - \`Copy\` (Double Rectangle) with discriminator \`copy_no\` (dashed underline) and attribute \`condition\`.
   - Owned by \`Book\` via identifying relationship \`has_copy\` (Double Diamond, 1:N, Total participation on Copy side). Complete PK of Copy = \`(ISBN, copy_no)\`.
3. **Relationships & Cardinalities**:
   - \`Book\` M:N \`Author\` (\`written_by\`) — Total participation on Book.
   - \`Member\` 1:N \`Loan\` (\`borrows\`) — Total on Loan, Partial on Member.
   - \`Copy\` 1:N \`Loan\` (\`for_copy\`) — Total on Loan, Partial on Copy.

### Part B: Mapped Relational Schema (7-Step Algorithm)
- **Step 1 (Strong Entities)**:
  - \`Book\` (**ISBN**, title, publisher, year)
  - \`Author\` (**author_id**, name)
  - \`Member\` (**member_id**, name)
- **Step 2 (Weak Entity)**:
  - \`Copy\` (**ISBN** [FK → Book], **copy_no**, condition)
- **Step 3 (Multivalued Attribute)**:
  - \`Member_Phone\` (**member_id** [FK → Member], **phone_number**)
- **Step 5 (1:N Relationships merged into Loan)**:
  - \`Loan\` (**loan_id**, member_id [FK → Member, NOT NULL], ISBN, copy_no, borrow_date NOT NULL, due_date NOT NULL, return_date)
    *with composite FK (ISBN, copy_no) → Copy(ISBN, copy_no).*
- **Step 6 (M:N Relationship)**:
  - \`Written_By\` (**ISBN** [FK → Book], **author_id** [FK → Author])`
  },
  {
    id: 'q2',
    lecture: 'Lecture 14',
    category: 'ER / EER Modelling & Mapping',
    marks: 8,
    difficulty: 'Standard',
    question:
      'Consider an EER ISA hierarchy where Account(acc_no, balance) is specialized into Savings(interest_rate) and Checking(overdraft_limit). Assume every account must be either Savings or Checking, and cannot be both.\n(a) State the disjointness and completeness constraints.\n(b) Map this hierarchy into relational tables using all three ISA mapping methods (A, B, and C).\n(c) Compare the three methods and justify which method is best here — and how your answer would change if an account could be BOTH Savings and Checking.',
    hints: [
      'Identify (d, total) for part (a).',
      'Write exact schemas with PKs, FKs, and CHECK constraints for Methods A, B, and C.',
      'Explain why Method B fails when overlapping (data duplication & update anomalies).'
    ],
    solution: `### (a) ISA Constraints
- **Disjointness**: **Disjoint (d)** — an account cannot be both Savings and Checking.
- **Completeness**: **Total** (double line) — every Account must belong to one of the two subclasses.

### (b) Relational Mapping (3 Methods)
**Method A (Superclass + Subclass tables):**
- \`Account\` (**acc_no**, balance)
- \`Savings\` (**acc_no** [FK → Account], interest_rate)
- \`Checking\` (**acc_no** [FK → Account], overdraft_limit)

**Method B (Only Subclass tables — superclass attributes duplicated):**
- \`Savings\` (**acc_no**, balance, interest_rate)
- \`Checking\` (**acc_no**, balance, overdraft_limit)

**Method C (Single Table with Discriminator):**
- \`Account\` (**acc_no**, balance, acc_type CHECK (acc_type IN ('savings','checking')), interest_rate, overdraft_limit)

### (c) Comparison & Justification
- **For Disjoint + Total**: **Method B** is ideal if Savings and Checking are mostly queried separately (no JOINs, no NULLs). **Method C** is also acceptable here because subclasses differ by only 1 column each (no JOINs, minor NULLs). **Method A** is safest if another table (e.g., \`Transaction\`) needs a single Foreign Key referencing \`Account(acc_no)\`.
- **If Overlapping (o)**: **Method B becomes inappropriate** because an account that is both Savings and Checking would have its \`balance\` duplicated in two tables, causing redundancy and update anomalies. **Method A** must be used instead.`
  },
  {
    id: 'q3',
    lecture: 'Lecture 14',
    category: 'Conceptual & Proofs',
    marks: 6,
    difficulty: 'Standard',
    question:
      '(a) Explain why Aggregation in EER is preferred over a ternary relationship when modelling: "Students work on Projects, and an Instructor may guide a Student’s work on a Project."\n(b) Show why collapsing an M:N relationship (Student takes Course) into a single Foreign Key column on the Student table is fundamentally flawed.',
    hints: [
      'Compare simultaneous participation requirement in ternary vs. independent existence in aggregation.',
      'Explain single-value limitation of a scalar FK column (1NF/multiplicity loss).'
    ],
    solution: `### (a) Aggregation vs. Ternary Relationship
- A **ternary relationship** \`guides(Student, Project, Instructor)\` requires all three entities to participate **simultaneously** in every relationship instance. Thus, you cannot record that a Student is working on a Project before an Instructor is assigned (unless you abuse NULLs in a primary key, which is forbidden).
- **Aggregation** treats the binary relationship \`works_on(Student, Project)\` as a higher-level abstract entity. This allows \`works_on\` instances to exist independently, and an Instructor can optionally be linked via \`guides\` referencing the \`works_on\` table's key.

### (b) Why M:N Cannot Be Mapped with a Single Foreign Key
- Adding \`course_id\` as a foreign key in \`Student(id, name, course_id)\` restricts each student row to store **at most one** course (violating the M:N cardinality, turning it into N:1).
- Trying to store multiple courses in one cell (\`"CS101, CS303"\`) violates **1NF** and breaks referential integrity.
- Duplicating the student row for each course violates the **Primary Key** uniqueness of \`student.id\` and introduces massive redundancy. Therefore, a separate **junction table** \`takes(id, course_id)\` is mandatory.`
  },
  {
    id: 'q4',
    lecture: 'Lecture 15',
    category: 'Design Critique & Connection Traps',
    marks: 8,
    difficulty: 'Exam Favorite',
    question:
      'Explain the difference between a Fan Trap and a Chasm Trap in ER modelling.\nFor EACH trap:\n1. Draw/describe a concrete real-world schema scenario where the trap occurs.\n2. State the exact query failure/symptom it causes.\n3. Show how to resolve the trap structurally.',
    hints: [
      'Fan Trap: Two 1:N fanning out from one entity (e.g., Company/Division → Dept, Division → Staff).',
      'Chasm Trap: Optional participation breaking a transitive path (e.g., Branch → optional Staff → Property).',
      'Both are fixed by adding a direct relationship.'
    ],
    solution: `### 1. Fan Trap
- **Definition**: Occurs when two \`1:N\` relationships fan out from the same central entity, creating an ambiguous pathway between the two outer entities.
- **Scenario**: \`Division (1) —has— (N) Department\` and \`Division (1) —employs— (N) Staff\`.
- **Symptom**: Joining \`Department\` and \`Staff\` through \`Division\` produces a Cartesian-like ambiguous join — you can tell which Division a Staff member works in, but **cannot determine which specific Department** they belong to.
- **Resolution**: Add a direct \`1:N\` relationship between \`Department\` and \`Staff\` (or restructure the path as \`Division 1:N Department 1:N Staff\`).

### 2. Chasm Trap
- **Definition**: Occurs when a model suggests the existence of a relationship path between two entities, but **partial (optional) participation** along the intermediate entity breaks the path.
- **Scenario**: \`Branch (1) —employs— (0..N) Staff (0..1) —oversees— (0..N) Property\`.
- **Symptom**: **Missing rows / unreachable entities**. If a Property is newly listed at a Branch and has NOT yet been assigned to a Staff member (optional FK is NULL), querying "List all properties managed by Branch B1" via Staff will silently **omit** that property!
- **Resolution**: Add a direct, mandatory relationship \`Branch (1) —owns— (N) Property\`.`
  },
  {
    id: 'q5',
    lecture: 'Lecture 15',
    category: 'Design Critique & Connection Traps',
    marks: 6,
    difficulty: 'Standard',
    question:
      'A junior developer designs an e-commerce schema with a single table `Order_Record(order_id, cust_id, cust_name, cust_email, prod_id, prod_name, current_price, qty)` and uses `cust_email` as the Customer primary key in a later revision, while making all foreign keys nullable "just in case".\nCritique this design by identifying FOUR distinct database design pitfalls from Lecture 15 and explaining the exact fix for each.',
    hints: [
      'Pitfall 1: Redundancy & Modification Anomalies ("One Big Table").',
      'Pitfall 2: Bad Primary Key (mutable natural key cust_email).',
      'Pitfall 3: Nullable Everything (nullable FKs weakening integrity).',
      'Pitfall 4: Missing History Modelling (storing current_price instead of unit_price at order time).'
    ],
    solution: `1. **Redundancy & Modification Anomalies ("One Big Table")**:
   - *Flaw*: Customer and product details repeat on every order line, causing Update, Insertion (can't add a product without an order), and Deletion anomalies.
   - *Fix*: Decompose into \`Customer\`, \`Product\`, \`Orders\`, and \`Order_Line\` tables.
2. **Bad Primary Key (Mutable Natural Key)**:
   - *Flaw*: Using \`cust_email\` as PK is risky because users change email addresses, forcing expensive cascading updates across referencing tables.
   - *Fix*: Use a stable surrogate key \`cust_id\` as PK, and place a \`UNIQUE\` constraint on \`cust_email\`.
3. **Nullable Foreign Keys ("Nullable Everything")**:
   - *Flaw*: Making FKs nullable "just in case" weakens referential/domain integrity, forces 3-valued SQL logic, and allows orphan records (e.g., an order with no customer).
   - *Fix*: Declare mandatory FKs as \`NOT NULL\`; only permit NULL when participation is genuinely optional.
4. **Failure to Model Time & History (Price Changes)**:
   - *Flaw*: Referencing only \`Product.current_price\` loses historical accuracy whenever a product's price changes in the future.
   - *Fix*: Store \`unit_price_paid\` directly on the \`Order_Line\` table at the moment of purchase.`
  },
  {
    id: 'q6',
    lecture: 'Lecture 16',
    category: 'Conceptual & Proofs',
    marks: 6,
    difficulty: 'Exam Favorite',
    question:
      'Using ONLY Armstrong’s three axioms (Reflexivity, Augmentation, and Transitivity), formally prove the following derived inference rules:\n(a) Pseudotransitivity Rule: If X → Y and WY → Z, then WX → Z.\n(b) Decomposition Rule: If X → YZ, then X → Y and X → Z.',
    hints: [
      'For Pseudotransitivity: Augment X → Y with W to get WX → WY, then apply Transitivity.',
      'For Decomposition: Use Reflexivity on YZ ⊇ Y to get YZ → Y, then apply Transitivity.'
    ],
    solution: `### (a) Proof of Pseudotransitivity (X → Y, WY → Z ⟹ WX → Z)
1. \`X → Y\` *(Given)*
2. \`WX → WY\` *(Augmentation on step 1 with attribute set W)*
3. \`WY → Z\` *(Given)*
4. \`WX → Z\` *(Transitivity on steps 2 and 3)*. **Q.E.D.**

### (b) Proof of Decomposition (X → YZ ⟹ X → Y and X → Z)
1. \`X → YZ\` *(Given)*
2. Since \`Y ⊆ YZ\`, we have \`YZ → Y\` *(Reflexivity)*
3. \`X → Y\` *(Transitivity on steps 1 and 2)*
4. Similarly, since \`Z ⊆ YZ\`, we have \`YZ → Z\` *(Reflexivity)*
5. \`X → Z\` *(Transitivity on steps 1 and 4)*. **Q.E.D.**`
  },
  {
    id: 'q7',
    lecture: 'Lecture 16',
    category: 'FD, Closure, Keys & Minimal Cover',
    marks: 8,
    difficulty: 'Exam Favorite',
    question:
      'Given relation schema R(A, B, C, D, E) and functional dependency set:\nF = { A → BC,  CD → E,  B → D,  E → A }\n(a) Compute the attribute closures A⁺ and B⁺ step by step.\n(b) Find ALL candidate keys of R.\n(c) List all prime attributes and non-prime attributes of R.',
    hints: [
      'Notice the cycle: A → BC → D → E → A! So A, E, BC, and CD might all be keys.',
      'Check minimality carefully for every superkey.'
    ],
    solution: `### (a) Step-by-Step Attribute Closures
**Computing A⁺:**
- Start: \`{A}\`
- Apply \`A → BC\`: \`{A, B, C}\`
- Apply \`B → D\`: \`{A, B, C, D}\`
- Apply \`CD → E\` (since C, D ∈ result): \`{A, B, C, D, E}\`
- **Result**: \`A⁺ = {A, B, C, D, E} = R\` (So **A** is a candidate key).

**Computing B⁺:**
- Start: \`{B}\`
- Apply \`B → D\`: \`{B, D}\`
- No other FD has its LHS contained in \`{B, D}\`.
- **Result**: \`B⁺ = {B, D}\` (Not a superkey).

### (b) Finding ALL Candidate Keys
- Since \`E → A\` and \`A⁺ = R\`, we have \`E⁺ = {E, A, B, C, D} = R\`. Minimal ⇒ **E** is a candidate key.
- Check singletons: \`B⁺ = {B,D}\`, \`C⁺ = {C}\`, \`D⁺ = {D}\`. None are superkeys.
- Check pairs from \`{B, C, D}\` (excluding A and E since they are already keys):
  - \`(BC)⁺\`: \`{B,C} → {B,C,D}\` (via B→D) \`→ {B,C,D,E}\` (via CD→E) \`→ {A,B,C,D,E}\` (via E→A). Neither B nor C alone is a key ⇒ **BC** is a candidate key.
  - \`(CD)⁺\`: \`{C,D} → {C,D,E}\` (via CD→E) \`→ {A,C,D,E}\` (via E→A) \`→ {A,B,C,D,E}\` (via A→BC). Neither C nor D alone is a key ⇒ **CD** is a candidate key.
  - \`(BD)⁺ = {B,D}\` (not a key).
- **All Candidate Keys**: **A, E, BC, CD**.

### (c) Prime vs. Non-Prime Attributes
- **Prime Attributes** (appear in at least one candidate key): **A, B, C, D, E** (ALL attributes are prime!).
- **Non-Prime Attributes**: **None (∅)**.`
  },
  {
    id: 'q8',
    lecture: 'Lecture 16',
    category: 'FD, Closure, Keys & Minimal Cover',
    marks: 8,
    difficulty: 'Exam Favorite',
    question:
      'Compute a canonical (minimal) cover Fc for the following set of functional dependencies, showing all three steps clearly:\nF = { A → BC,  B → C,  A → B,  AB → C,  AC → D }',
    hints: [
      'Step 1: Split A → BC into A → B and A → C.',
      'Step 2: Test extraneous LHS attributes on AB → C and AC → D using closures!',
      'Step 3: Test each remaining FD for redundancy by computing LHS⁺ without that FD.'
    ],
    solution: `### Step 1: Split Right-Hand Sides (Singleton RHS)
\`F₁ = { A → B,  A → C,  B → C,  AB → C,  AC → D }\` *(removed duplicate A → B)*.

### Step 2: Remove Extraneous LHS Attributes
- Check \`AB → C\`:
  - Is \`A\` extraneous? Compute \`B⁺\` under \`F₁\`: \`B⁺ = {B, C}\`. Since \`C ∈ B⁺\`, **A is extraneous**! Replace \`AB → C\` with \`B → C\` (duplicate, so drop).
  - Current set: \`{ A → B,  A → C,  B → C,  AC → D }\`.
- Check \`AC → D\`:
  - Is \`C\` extraneous? Compute \`A⁺\` under current set: \`A → B\`, \`B → C\`, \`AC → D\` ⇒ \`A⁺ = {A, B, C, D}\`. Since \`D ∈ A⁺\` (or more directly, \`C ∈ A⁺\`), **C is extraneous**! Replace \`AC → D\` with \`A → D\`.
  - Current set: \`F₂ = { A → B,  A → C,  B → C,  A → D }\`.

### Step 3: Remove Redundant FDs
- Check \`A → B\` under \`F₂ − {A → B}\`: \`A⁺ = {A, C, D}\`. \`B ∉ A⁺\` ⇒ **Keep**.
- Check \`A → C\` under \`F₂ − {A → C}\`: \`A⁺\`: \`A → B\`, \`B → C\` ⇒ \`{A, B, C, D}\`. Since \`C ∈ A⁺\`, **\`A → C\` is redundant — DROP IT!**
- Check \`B → C\` under \`{A → B, A → D}\`: \`B⁺ = {B}\`. \`C ∉ B⁺\` ⇒ **Keep**.
- Check \`A → D\` under \`{A → B, B → C}\`: \`A⁺ = {A, B, C}\`. \`D ∉ A⁺\` ⇒ **Keep**.

### Final Minimal Cover
**\`Fc = { A → B,  B → C,  A → D }\`**`
  },
  {
    id: 'q9',
    lecture: 'Lecture 17',
    category: 'Normalization (1NF–BCNF–4NF)',
    marks: 10,
    difficulty: 'Exam Favorite',
    question:
      'Consider the relation schema R(A, B, C, D, E) with minimal cover:\nFc = { A → B,  BC → D,  A → E }\n(a) Find the candidate key(s) of R.\n(b) Determine the highest normal form (1NF, 2NF, 3NF, or BCNF) that R currently satisfies. Justify precisely.\n(c) Apply the 3NF Synthesis Algorithm step by step to decompose R into a lossless, dependency-preserving 3NF schema.',
    hints: [
      'A and C never appear on any RHS → AC must be in every candidate key.',
      'Check A → B and A → E against composite key AC (Partial Dependency → fails 2NF!).',
      'Don’t forget Step 3 of 3NF Synthesis: check if any synthesized table contains AC!'
    ],
    solution: `### (a) Candidate Key(s)
- Attributes appearing on NO RHS: **A, C** (must be in every candidate key).
- Compute \`(AC)⁺\`: \`{A, C} → {A, B, C, E}\` (via A→B, A→E) \`→ {A, B, C, D, E}\` (via BC→D).
- Since \`(AC)⁺ = R\` and both A and C are mandatory, the **unique candidate key is AC**.
- Prime attributes: \`{A, C}\`. Non-prime attributes: \`{B, D, E}\`.

### (b) Highest Normal Form
- **1NF** (assuming atomic attributes).
- **Fails 2NF**: In \`A → B\` and \`A → E\`, non-prime attributes \`B\` and \`E\` depend on \`A\`, which is a **proper subset** of the composite candidate key \`AC\` (Partial Dependency).
- Therefore, the highest normal form R satisfies is **1NF**.

### (c) 3NF Synthesis Algorithm
- **Step 1 (Minimal Cover)**: Already given as \`Fc = { A → B,  BC → D,  A → E }\`.
- **Step 2 (Combine same-LHS FDs into relations)**:
  - Combine \`A → B\` and \`A → E\` into \`A → BE\` ⇒ **\`R₁(A, B, E)\`** (Key: A)
  - From \`BC → D\` ⇒ **\`R₂(B, C, D)\`** (Key: BC)
- **Step 3 (Ensure Candidate Key of R is Present)**:
  - Candidate key of R is \`AC\`. Does \`R₁(A,B,E)\` or \`R₂(B,C,D)\` contain \`AC\`? **NO!**
  - Therefore, add **\`R₃(A, C)\`** (Key: AC) to guarantee a lossless join.
- **Step 4 (Remove Subset Relations)**:
  - None of \`R₁, R₂, R₃\` is a subset of another.

### Final 3NF Schema (Lossless & Dependency-Preserving)
**\`R₁(A, B, E)\`,  \`R₂(B, C, D)\`,  \`R₃(A, C)\`**`
  },
  {
    id: 'q10',
    lecture: 'Lecture 17 & 18',
    category: 'Normalization (1NF–BCNF–4NF)',
    marks: 10,
    difficulty: 'Tricky / High-Yield',
    question:
      'Consider relation R(A, B, C, D) with F = { AB → C,  C → D,  D → A }.\n(a) Find ALL candidate keys of R.\n(b) Determine whether R is in 2NF, 3NF, and BCNF. Justify each clearly.\n(c) Decompose R into BCNF using the BCNF decomposition algorithm. Is your decomposition lossless? Is it dependency-preserving? Show proof.',
    hints: [
      'B never appears on any RHS → B must be in every candidate key.',
      'Check (AB)⁺, (BC)⁺, (BD)⁺ — all three are candidate keys!',
      'Because ALL attributes A, B, C, D are prime, 3NF is satisfied automatically! But C → D and D → A violate BCNF.'
    ],
    solution: `### (a) Candidate Keys
- \`B\` appears on no RHS ⇒ \`B\` must be in every key. \`B⁺ = {B}\`.
- Test pairs with B:
  - \`(AB)⁺ = {A, B, C, D}\` ⇒ **AB** is a candidate key.
  - \`(BC)⁺ = {B, C, D, A}\` ⇒ **BC** is a candidate key.
  - \`(BD)⁺ = {B, D, A, C}\` ⇒ **BD** is a candidate key.
- **Candidate Keys**: **AB, BC, BD**.
- **Prime Attributes**: \`{A, B, C, D}\` (every attribute is prime!).

### (b) Normal Form Analysis
- **2NF**: **YES** (there are no non-prime attributes at all, so no non-prime attribute can be partially dependent).
- **3NF**: **YES** (every non-trivial FD has a prime attribute on its RHS, satisfying Condition 2 of 3NF).
- **BCNF**: **NO**. Both \`C → D\` (\`C⁺ = {C, D, A} ≠ R\`) and \`D → A\` (\`D⁺ = {D, A} ≠ R\`) have non-superkey determinants.

### (c) BCNF Decomposition
1. Pick violating FD \`C → D\` on \`R(A,B,C,D)\` (note: \`C⁺ = {C, D, A}\` or decompose directly on \`C → D\`):
   - Split on \`D → A\` first: \`D⁺ = {D, A}\` ⇒
     - \`R₁(D, A)\` with FD \`D → A\` (Key: D — **in BCNF**).
     - \`R₂(B, C, D)\` with projected FD \`C → D\` (Key: BC — **NOT BCNF** because C is not a superkey of R₂).
2. Decompose \`R₂(B, C, D)\` on \`C → D\`:
   - \`R₂ₐ(C, D)\` with FD \`C → D\` (Key: C — **in BCNF**).
   - \`R₂ᵦ(B, C)\` with no non-trivial FDs (Key: BC — **in BCNF**).

- **Final BCNF Schema**: \`R₁(D, A)\`, \`R₂ₐ(C, D)\`, \`R₂ᵦ(B, C)\`.
- **Lossless?** **YES** — guaranteed by BCNF algorithm (\`R₂ₐ ∩ R₂ᵦ = C → CD\`, and \`R₁ ∩ R₂ = D → DA\`).
- **Dependency-Preserving?** **NO** — the projected FDs are only \`{D → A, C → D}\`. Under these, \`(AB)⁺ = {A, B}\`, which does NOT contain \`C\`, so \`AB → C\` is **LOST**.`
  },
  {
    id: 'q11',
    lecture: 'Lecture 17',
    category: 'Conceptual & Proofs',
    marks: 6,
    difficulty: 'Tricky / High-Yield',
    question:
      'Are the properties "Lossless-Join" and "Dependency-Preserving" independent of each other?\nProve your answer by giving:\n(a) A concrete decomposition that is Dependency-Preserving but LOSSY.\n(b) A concrete decomposition that is Lossless-Join but NOT Dependency-Preserving.',
    hints: [
      'For (a): Use R(A,B,C), F = {A → B, C → B} split into (A,B) and (B,C).',
      'For (b): Use teach(S, C, I) with {I → C, SC → I} split into (I,C) and (I,S).'
    ],
    solution: `**Yes, Lossless-Join and Dependency Preservation are orthogonal (independent) properties.**

### (a) Dependency-Preserving but LOSSY
- **Schema**: \`R(A, B, C)\` with \`F = { A → B,  C → B }\`.
- **Decomposition**: \`R₁(A, B)\` and \`R₂(B, C)\`.
- **Dependency-Preserving? YES**: \`A → B\` is preserved in \`R₁\`, and \`C → B\` is preserved in \`R₂\`. So \`(F₁ ∪ F₂)⁺ = F⁺\`.
- **Lossless? NO (Lossy)**: \`R₁ ∩ R₂ = {B}\`. Computing \`B⁺ = {B}\`, which determines neither \`R₁(A,B)\` nor \`R₂(B,C)\`. Rejoining \`R₁ ⋈ R₂\` on \`B\` creates spurious tuples!

### (b) Lossless-Join but NOT Dependency-Preserving
- **Schema**: \`teach(Student, Course, Instructor)\` with \`F = { Instructor → Course,  (Student, Course) → Instructor }\`.
- **Decomposition**: \`R₁(Instructor, Course)\` and \`R₂(Instructor, Student)\`.
- **Lossless? YES**: \`R₁ ∩ R₂ = {Instructor}\`, and \`Instructor → Course\` implies \`Instructor → R₁\`.
- **Dependency-Preserving? NO**: \`(Student, Course) → Instructor\` spans across both tables and cannot be derived from \`F₁ ∪ F₂ = {Instructor → Course}\`.`
  },
  {
    id: 'q12',
    lecture: 'Lecture 18',
    category: 'Normalization (1NF–BCNF–4NF)',
    marks: 8,
    difficulty: 'Exam Favorite',
    question:
      'Consider a relation `Course_Offering(course, instructor, textbook)` where:\n• A course can be taught by multiple instructors, and can use multiple textbooks.\n• The set of textbooks for a course is completely independent of which instructor teaches the course.\n(a) Identify all non-trivial FDs and MVDs in this relation.\n(b) What is the highest normal form this relation currently satisfies (up to 4NF)? Why?\n(c) Explain the exact redundancy problem (with a 4-row sample table) and normalize the relation to 4NF.',
    hints: [
      'No non-trivial FDs exist → sole candidate key is (course, instructor, textbook) → satisfies BCNF!',
      'MVDs: course ↠ instructor and course ↠ textbook (course is not a superkey → violates 4NF).',
      'Split into (course, instructor) and (course, textbook).'
    ],
    solution: `### (a) FDs and MVDs
- **Non-trivial FDs**: **None**. Every combination of \`(course, instructor, textbook)\` is required for uniqueness, so the sole candidate key is \`(course, instructor, textbook)\`.
- **Non-trivial MVDs**: \`course ↠ instructor\` and \`course ↠ textbook\`.

### (b) Highest Normal Form
- Satisfies **BCNF** (vacuously, since there are no non-trivial FDs to violate BCNF).
- **Violates 4NF**: For the non-trivial MVD \`course ↠ instructor\`, the determinant \`course\` is **not a superkey**.

### (c) Cross-Product Redundancy & 4NF Decomposition
Suppose \`CS303\` has 2 instructors (\`Dhar\`, \`Rao\`) and 2 textbooks (\`Silberschatz\`, \`Elmasri\`). We must store \`2 × 2 = 4\` rows:
- \`(CS303, Dhar, Silberschatz)\`, \`(CS303, Dhar, Elmasri)\`, \`(CS303, Rao, Silberschatz)\`, \`(CS303, Rao, Elmasri)\`.
Adding 1 new textbook requires inserting a row for **every** instructor!

**4NF Decomposition** (split on \`course ↠ instructor\`):
- \`Course_Instructor\` (**course**, **instructor**)
- \`Course_Textbook\` (**course**, **textbook**)
Both relations are in 4NF, eliminate Cartesian redundancy, and rejoin losslessly.`
  },
  {
    id: 'q13',
    lecture: 'Lecture 18',
    category: 'Conceptual & Proofs',
    marks: 6,
    difficulty: 'Standard',
    question:
      '(a) State the exact structural condition under which a 3NF relation fails to be in BCNF.\n(b) Explain the "Fundamental Trade-off" between 3NF and BCNF. Give a concrete scenario where a database architect should consciously stop at 3NF instead of decomposing to BCNF.\n(c) When is intentional denormalization justified in production systems, and what three safeguards must accompany it?',
    hints: [
      'Condition: Overlapping composite candidate keys + FD X → A where A is prime and X is not a superkey.',
      'Trade-off: Zero FD redundancy (BCNF) vs. cheap single-table FD enforcement (3NF).',
      'Denormalization: OLAP/read-heavy dashboards; safeguards = normalize first, document, guard with triggers/app logic.'
    ],
    solution: `### (a) When 3NF ≠ BCNF
A relation in 3NF fails BCNF **if and only if** it has **overlapping composite candidate keys** and a non-trivial FD \`X → A\` where \`A\` is a **prime attribute** (allowed by 3NF's escape hatch), but \`X\` is **not a superkey** (forbidden by BCNF). If all candidate keys are single attributes or disjoint, then \`3NF ⟹ BCNF\`.

### (b) The Fundamental Trade-off & Choosing 3NF
- You cannot always simultaneously have **BCNF + Lossless Join + Dependency Preservation**. Lossless join is mandatory, so you must choose between BCNF (zero FD redundancy, may lose dep. preservation) and 3NF (always dep.-preserving, tolerates minor redundancy).
- **When to stop at 3NF**: In \`address(street, city, zip)\` with \`{zip → city, (street, city) → zip}\`, decomposing to BCNF splits \`(street, city) → zip\` across two tables. If enforcing that every \`(street, city)\` maps to a unique \`zip\` on every \`INSERT/UPDATE\` is a critical business rule, **staying in 3NF** allows cheap, real-time enforcement via a single-table \`UNIQUE\` constraint rather than expensive multi-table join triggers.

### (c) Safe Denormalization
- **When justified**: Read-heavy analytical workloads (OLAP data warehouses using star schemas) or caching/reporting dashboards where join overhead is a measured bottleneck.
- **Three Safeguards**: (1) Always normalize to 3NF/BCNF first; (2) Document the denormalization and keep redundant columns derivable; (3) Enforce consistency using database triggers or controlled application logic.`
  },
  {
    id: 'q14',
    lecture: 'Lecture 17',
    category: 'Normalization (1NF–BCNF–4NF)',
    marks: 8,
    difficulty: 'Standard',
    question:
      'Normalize the following relation step by step from 1NF → 2NF → 3NF, clearly identifying the candidate key, every partial dependency, and every transitive dependency at each stage:\n`Order_Line(order_id, product_id, product_name, qty, cust_id, cust_city)`\nGiven FDs:\n• `order_id → cust_id, cust_city`\n• `product_id → product_name`\n• `cust_id → cust_city`\n• `(order_id, product_id) → qty`',
    hints: [
      'Key is (order_id, product_id).',
      'Two partial dependencies: product_id → product_name and order_id → cust_id, cust_city.',
      'After reaching 2NF, Orders(order_id, cust_id, cust_city) still has transitive dependency order_id → cust_id → cust_city!'
    ],
    solution: `### Step 0: Candidate Key
- \`order_id\` and \`product_id\` appear on no RHS.
- \`(order_id, product_id)⁺\` determines all 6 attributes ⇒ **Candidate Key = \`(order_id, product_id)\`**.

### Step 1: 1NF → 2NF (Eliminate Partial Dependencies)
- **Violations of 2NF**:
  1. \`product_id → product_name\` (depends only on \`product_id\`, part of key).
  2. \`order_id → cust_id, cust_city\` (depends only on \`order_id\`, part of key).
- **2NF Decomposition**:
  - \`Product\` (**product_id**, product_name)
  - \`Orders\` (**order_id**, cust_id, cust_city)
  - \`Line\` (**order_id** [FK], **product_id** [FK], qty)

### Step 2: 2NF → 3NF (Eliminate Transitive Dependencies)
- \`Product\` and \`Line\` are already in 3NF/BCNF.
- **Violation of 3NF in \`Orders\`**: \`order_id → cust_id\` and \`cust_id → cust_city\` (Transitive Dependency via non-prime \`cust_id\`).
- **3NF Decomposition of \`Orders\`**:
  - \`Orders\` (**order_id**, cust_id [FK → Customer])
  - \`Customer\` (**cust_id**, cust_city)

### Final 3NF (and BCNF) Schema
1. \`Product\` (**product_id**, product_name)
2. \`Customer\` (**cust_id**, cust_city)
3. \`Orders\` (**order_id**, cust_id [FK → Customer])
4. \`Line\` (**order_id** [FK → Orders], **product_id** [FK → Product], qty)`
  }
];

// ============================================================================
// INTERACTIVE ATTRIBUTE CLOSURE & CANDIDATE KEY SOLVER ENGINE
// ============================================================================

function parseFDs(fdText) {
  const fds = [];
  const rawParts = fdText.split(/[,;\n]+/).map((s) => s.trim()).filter(Boolean);
  for (const part of rawParts) {
    const arrowSplit = part.split(/->|→/);
    if (arrowSplit.length !== 2) continue;
    const lhs = arrowSplit[0].replace(/[^A-Za-z0-9]/g, '').split('');
    const rhs = arrowSplit[1].replace(/[^A-Za-z0-9]/g, '').split('');
    if (lhs.length > 0 && rhs.length > 0) {
      fds.push({
        lhs: Array.from(new Set(lhs)),
        rhs: Array.from(new Set(rhs)),
        raw: `${lhs.join('')} → ${rhs.join('')}`
      });
    }
  }
  return fds;
}

function computeClosureWithTrace(startAttrs, fds) {
  const result = new Set(startAttrs);
  const steps = [`Start: {${Array.from(result).sort().join(', ')}}`];
  let changed = true;

  while (changed) {
    changed = false;
    for (const fd of fds) {
      const lhsPresent = fd.lhs.every((a) => result.has(a));
      if (lhsPresent) {
        const added = [];
        for (const r of fd.rhs) {
          if (!result.has(r)) {
            result.add(r);
            added.push(r);
            changed = true;
          }
        }
        if (added.length > 0) {
          steps.push(`Apply ${fd.raw} → add {${added.join(', ')}} ⇒ {${Array.from(result).sort().join(', ')}}`);
        }
      }
    }
  }
  return { closure: Array.from(result).sort(), steps };
}

function findAllCandidateKeys(allAttrs, fds) {
  if (allAttrs.length === 0 || allAttrs.length > 10) return [];
  const rhsAll = new Set();
  fds.forEach((fd) => fd.rhs.forEach((a) => rhsAll.add(a)));

  const mustInclude = allAttrs.filter((a) => !rhsAll.has(a));
  const others = allAttrs.filter((a) => rhsAll.has(a));

  const superkeys = [];
  const totalSubsets = 1 << others.length;

  for (let mask = 0; mask < totalSubsets; mask++) {
    const candidate = [...mustInclude];
    for (let i = 0; i < others.length; i++) {
      if (mask & (1 << i)) candidate.push(others[i]);
    }
    if (candidate.length === 0) continue;
    const { closure } = computeClosureWithTrace(candidate, fds);
    if (closure.length === allAttrs.length) {
      superkeys.push(candidate.sort());
    }
  }

  // Filter minimal superkeys
  superkeys.sort((a, b) => a.length - b.length);
  const candidateKeys = [];
  for (const sk of superkeys) {
    const isSupersetOfExisting = candidateKeys.some((ck) => ck.every((a) => sk.includes(a)));
    if (!isSupersetOfExisting) {
      candidateKeys.push(sk);
    }
  }
  return candidateKeys;
}

const CLOSURE_PRESETS = [
  {
    name: 'Lec 16 Exercise (Cyclic)',
    attrs: 'A,B,C,D,E',
    fds: 'A->BC, CD->E, B->D, E->A',
    query: 'A'
  },
  {
    name: 'Lec 17 Synthesis Ex',
    attrs: 'A,B,C,D,E',
    fds: 'A->B, BC->D, A->E',
    query: 'AC'
  },
  {
    name: 'Lec 18 3NF≠BCNF (R)',
    attrs: 'A,B,C,D',
    fds: 'AB->C, C->D, D->A',
    query: 'BC'
  },
  {
    name: 'Lec 18 teach(S,C,I)',
    attrs: 'S,C,I',
    fds: 'I->C, SC->I',
    query: 'SI'
  }
];

// ============================================================================
// HELPER COMPONENT FOR FORMATTED SOLUTION RENDERING
// ============================================================================

const SolutionRenderer = ({ text }) => {
  const lines = text.split('\n');
  return (
    <div className="space-y-2 text-sm leading-relaxed">
      {lines.map((line, idx) => {
        if (line.startsWith('### ')) {
          return (
            <h4 key={idx} className="font-bold text-indigo-700 dark:text-indigo-300 pt-2 text-base">
              {line.replace('### ', '')}
            </h4>
          );
        }
        if (line.trim() === '') return <div key={idx} className="h-1" />;

        // Parse bold (**text**) and inline code (`text`)
        const parts = line.split(/(\*\*.*?\*\*|`.*?`)/g);
        const isBullet = line.trim().startsWith('- ') || /^\d+\.\s/.test(line.trim());

        return (
          <p key={idx} className={isBullet ? 'pl-4 -indent-2' : ''}>
            {parts.map((part, pIdx) => {
              if (part.startsWith('**') && part.endsWith('**')) {
                return (
                  <strong key={pIdx} className="font-semibold text-slate-900 dark:text-white">
                    {part.slice(2, -2)}
                  </strong>
                );
              }
              if (part.startsWith('`') && part.endsWith('`')) {
                return (
                  <code
                    key={pIdx}
                    className="px-1.5 py-0.5 mx-0.5 rounded bg-slate-200/80 dark:bg-slate-800 text-indigo-700 dark:text-indigo-300 font-mono text-xs"
                  >
                    {part.slice(1, -1)}
                  </code>
                );
              }
              return <span key={pIdx}>{part}</span>;
            })}
          </p>
        );
      })}
    </div>
  );
};

// ============================================================================
// MAIN APP COMPONENT
// ============================================================================

export default function App() {
  const [dark, setDark] = useState(false);
  const [activeTab, setActiveTab] = useState('notes'); // 'notes' | 'exam' | 'tools' | 'cheatsheet'
  const [activeLectureId, setActiveLectureId] = useState('lec13');
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');

  // Quick check reveal state
  const [revealedChecks, setRevealedChecks] = useState({});

  // Exam Bank state
  const [examFilter, setExamFilter] = useState('All');
  const [expandedSolutions, setExpandedSolutions] = useState({});
  const [expandedHints, setExpandedHints] = useState({});
  const [masteredQuestions, setMasteredQuestions] = useState({});

  // Closure Calculator state
  const [calcAttrs, setCalcAttrs] = useState('A,B,C,D,E');
  const [calcFds, setCalcFds] = useState('A->BC, CD->E, B->D, E->A');
  const [calcQuery, setCalcQuery] = useState('A');

  const toggleQuickCheck = (key) => {
    setRevealedChecks((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  const toggleSolution = (id) => {
    setExpandedSolutions((prev) => ({ ...prev, [id]: !prev[id] }));
  };

  const toggleHint = (id) => {
    setExpandedHints((prev) => ({ ...prev, [id]: !prev[id] }));
  };

  const toggleMastered = (id) => {
    setMasteredQuestions((prev) => ({ ...prev, [id]: !prev[id] }));
  };

  const activeLecture = useMemo(
    () => LECTURES.find((l) => l.id === activeLectureId) || LECTURES[0],
    [activeLectureId]
  );

  // Filtered Exam Questions
  const examCategories = [
    'All',
    'ER / EER Modelling & Mapping',
    'Design Critique & Connection Traps',
    'FD, Closure, Keys & Minimal Cover',
    'Normalization (1NF–BCNF–4NF)',
    'Conceptual & Proofs'
  ];

  const filteredQuestions = useMemo(() => {
    return EXAM_QUESTIONS.filter((q) => {
      const matchesCat = examFilter === 'All' || q.category === examFilter;
      const matchesSearch =
        !searchQuery.trim() ||
        q.question.toLowerCase().includes(searchQuery.toLowerCase()) ||
        q.solution.toLowerCase().includes(searchQuery.toLowerCase()) ||
        q.lecture.toLowerCase().includes(searchQuery.toLowerCase());
      return matchesCat && matchesSearch;
    });
  }, [examFilter, searchQuery]);

  // Closure Calculator computation
  const calcResults = useMemo(() => {
    const attrs = Array.from(
      new Set(
        calcAttrs
          .toUpperCase()
          .replace(/[^A-Z0-9]/g, '')
          .split('')
          .filter(Boolean)
      )
    ).sort();
    const fds = parseFDs(calcFds.toUpperCase());
    const queryAttrs = Array.from(
      new Set(
        calcQuery
          .toUpperCase()
          .replace(/[^A-Z0-9]/g, '')
          .split('')
          .filter(Boolean)
      )
    );
    const { closure, steps } = computeClosureWithTrace(queryAttrs, fds);
    const isSuperkey = attrs.length > 0 && attrs.every((a) => closure.includes(a));
    const candidateKeys = findAllCandidateKeys(attrs, fds);
    const primeAttrs = Array.from(new Set(candidateKeys.flat())).sort();
    const nonPrimeAttrs = attrs.filter((a) => !primeAttrs.includes(a));

    return { attrs, fds, queryAttrs, closure, steps, isSuperkey, candidateKeys, primeAttrs, nonPrimeAttrs };
  }, [calcAttrs, calcFds, calcQuery]);

  const masteredCount = Object.values(masteredQuestions).filter(Boolean).length;

  const renderDiagram = (type) => {
    switch (type) {
      case 'chen':
        return <ChenSymbolsSVG dark={dark} />;
      case 'weak':
        return <WeakEntitySVG dark={dark} />;
      case 'isa':
        return <ISAAggregationSVG dark={dark} />;
      case 'traps':
        return <TrapsSVG dark={dark} />;
      case 'nf':
        return <NormalFormsLadderSVG dark={dark} />;
      default:
        return null;
    }
  };

  return (
    <div className={dark ? 'dark' : ''}>
      <div className="min-h-screen bg-slate-50 dark:bg-slate-950 text-slate-900 dark:text-slate-100 transition-colors duration-200 flex flex-col">
        {/* TOP NAVIGATION HEADER */}
        <header className="sticky top-0 z-30 border-b border-slate-200 dark:border-slate-800 bg-white/90 dark:bg-slate-900/90 backdrop-blur-md">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-3">
            <div className="flex items-center gap-3 min-w-0">
              <button
                onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
                className="lg:hidden p-2 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800"
                aria-label="Toggle Menu"
              >
                {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
              </button>
              <div className="w-9 h-9 rounded-xl bg-indigo-600 text-white flex items-center justify-center shrink-0 shadow-sm">
                <Database className="w-5 h-5" />
              </div>
              <div className="truncate">
                <h1 className="font-bold text-sm sm:text-base tracking-tight truncate">
                  CSL303 / MAL505 — DBMS Module II
                </h1>
                <p className="text-xs text-slate-500 dark:text-slate-400 truncate">
                  IIT Bhilai • Database Design (Lectures 13–18)
                </p>
              </div>
            </div>

            {/* Desktop Tab Switcher */}
            <nav className="hidden md:flex items-center gap-1 bg-slate-100 dark:bg-slate-800 p-1 rounded-xl">
              {[
                { id: 'notes', label: 'Lecture Notes', icon: BookOpen },
                { id: 'exam', label: 'Written Exam Bank', icon: GraduationCap },
                { id: 'tools', label: 'FD & Key Solver', icon: Calculator },
                { id: 'cheatsheet', label: 'Cheat Sheets', icon: Layers }
              ].map((tab) => {
                const Icon = tab.icon;
                const active = activeTab === tab.id;
                return (
                  <button
                    key={tab.id}
                    onClick={() => setActiveTab(tab.id)}
                    className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition-all ${
                      active
                        ? 'bg-white dark:bg-slate-900 text-indigo-600 dark:text-indigo-400 shadow-sm'
                        : 'text-slate-600 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white'
                    }`}
                  >
                    <Icon className="w-3.5 h-3.5" />
                    {tab.label}
                  </button>
                );
              })}
            </nav>

            {/* Theme Toggle */}
            <button
              onClick={() => setDark(!dark)}
              className="p-2.5 rounded-xl border border-slate-200 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors shrink-0"
              aria-label="Toggle Theme"
            >
              {dark ? <Sun className="w-4 h-4 text-amber-400" /> : <Moon className="w-4 h-4 text-slate-600" />}
            </button>
          </div>

          {/* Mobile Tab Bar */}
          <div className="md:hidden flex border-t border-slate-200 dark:border-slate-800 overflow-x-auto px-2 py-1.5 gap-1">
            {[
              { id: 'notes', label: 'Notes', icon: BookOpen },
              { id: 'exam', label: 'Exam Bank', icon: GraduationCap },
              { id: 'tools', label: 'FD Solver', icon: Calculator },
              { id: 'cheatsheet', label: 'Cheat Sheets', icon: Layers }
            ].map((tab) => {
              const Icon = tab.icon;
              const active = activeTab === tab.id;
              return (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id)}
                  className={`flex-1 flex items-center justify-center gap-1.5 px-2.5 py-2 rounded-lg text-xs font-semibold whitespace-nowrap ${
                    active
                      ? 'bg-indigo-600 text-white'
                      : 'text-slate-600 dark:text-slate-300 bg-slate-100 dark:bg-slate-800'
                  }`}
                >
                  <Icon className="w-3.5 h-3.5" />
                  {tab.label}
                </button>
              );
            })}
          </div>
        </header>

        {/* MAIN BODY */}
        <div className="max-w-7xl w-full mx-auto px-4 sm:px-6 py-6 flex-1">
          {/* ============================================================== */}
          {/* TAB 1: COMPREHENSIVE LECTURE NOTES (LECTURES 13 - 18)          */}
          {/* ============================================================== */}
          {activeTab === 'notes' && (
            <div className="flex flex-col lg:flex-row gap-6">
              {/* Lecture Sidebar */}
              <aside
                className={`${
                  mobileMenuOpen ? 'block' : 'hidden'
                } lg:block w-full lg:w-72 shrink-0 space-y-2`}
              >
                <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 p-3 shadow-sm sticky top-24">
                  <p className="px-3 py-1.5 text-xs font-bold uppercase tracking-wider text-slate-400">
                    Module II Lectures
                  </p>
                  <div className="space-y-1 mt-1">
                    {LECTURES.map((lec) => {
                      const selected = lec.id === activeLectureId;
                      return (
                        <button
                          key={lec.id}
                          onClick={() => {
                            setActiveLectureId(lec.id);
                            setMobileMenuOpen(false);
                          }}
                          className={`w-full text-left px-3 py-2.5 rounded-xl transition-all flex items-start gap-2.5 ${
                            selected
                              ? 'bg-indigo-50 dark:bg-indigo-950/60 text-indigo-700 dark:text-indigo-300 border border-indigo-200 dark:border-indigo-800/60'
                              : 'hover:bg-slate-100 dark:hover:bg-slate-800/70 text-slate-700 dark:text-slate-300'
                          }`}
                        >
                          <span
                            className={`text-xs font-bold px-2 py-0.5 rounded-md shrink-0 mt-0.5 ${
                              selected
                                ? 'bg-indigo-600 text-white'
                                : 'bg-slate-200 dark:bg-slate-800 text-slate-600 dark:text-slate-400'
                            }`}
                          >
                            L{lec.number}
                          </span>
                          <div className="min-w-0">
                            <div className="text-sm font-semibold leading-snug">{lec.title}</div>
                            <div className="text-xs text-slate-500 dark:text-slate-400 truncate mt-0.5">
                              {lec.reading}
                            </div>
                          </div>
                        </button>
                      );
                    })}
                  </div>

                  {/* Quick jump to Exam Bank */}
                  <div className="mt-4 pt-3 border-t border-slate-200 dark:border-slate-800 px-1">
                    <button
                      onClick={() => setActiveTab('exam')}
                      className="w-full py-2.5 px-3 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold flex items-center justify-center gap-2 transition-colors shadow-sm"
                    >
                      <GraduationCap className="w-4 h-4" />
                      Practice Written Exam Questions
                    </button>
                  </div>
                </div>
              </aside>

              {/* Main Lecture Content */}
              <main className="flex-1 min-w-0 space-y-6">
                {/* Lecture Hero Banner */}
                <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 p-6 shadow-sm">
                  <div className="flex flex-wrap items-center gap-2 mb-3">
                    <span className={`text-xs font-bold px-2.5 py-1 rounded-full ${activeLecture.badgeColor}`}>
                      Lecture {activeLecture.number}
                    </span>
                    <span className="text-xs font-medium px-2.5 py-1 rounded-full bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300">
                      Reading: {activeLecture.reading}
                    </span>
                  </div>
                  <h2 className="text-2xl sm:text-3xl font-extrabold tracking-tight">
                    {activeLecture.title}
                  </h2>
                  <p className="text-slate-600 dark:text-slate-400 mt-1 text-sm sm:text-base">
                    {activeLecture.subtitle}
                  </p>

                  {/* Key Takeaways Box */}
                  <div className="mt-5 p-4 rounded-xl bg-indigo-50/70 dark:bg-indigo-950/30 border border-indigo-100 dark:border-indigo-900/50">
                    <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-indigo-700 dark:text-indigo-300 mb-2">
                      <Sparkles className="w-4 h-4" />
                      Key Takeaways
                    </div>
                    <ul className="space-y-1.5 text-sm text-slate-700 dark:text-slate-300">
                      {activeLecture.takeaways.map((t, i) => (
                        <li key={i} className="flex items-start gap-2">
                          <CheckCircle2 className="w-4 h-4 text-indigo-600 dark:text-indigo-400 shrink-0 mt-0.5" />
                          <span>{t}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                </div>

                {/* Detailed Concept Sections */}
                {activeLecture.sections.map((sec, idx) => (
                  <section
                    key={idx}
                    className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 p-6 shadow-sm"
                  >
                    <h3 className="text-lg font-bold text-slate-900 dark:text-white mb-3 flex items-center gap-2">
                      <Bookmark className="w-4 h-4 text-indigo-500 shrink-0" />
                      {sec.title}
                    </h3>

                    {sec.diagram && (
                      <div className="my-4 p-4 rounded-xl bg-slate-50 dark:bg-slate-950/70 border border-slate-200 dark:border-slate-800">
                        {renderDiagram(sec.diagram)}
                      </div>
                    )}

                    <div className="space-y-3 text-sm sm:text-[15px] leading-relaxed text-slate-700 dark:text-slate-300">
                      {sec.content.map((para, pIdx) => {
                        const colonIdx = para.indexOf(':');
                        if (colonIdx > 0 && colonIdx < 48) {
                          return (
                            <p key={pIdx}>
                              <strong className="text-slate-900 dark:text-white font-semibold">
                                {para.slice(0, colonIdx + 1)}
                              </strong>
                              {para.slice(colonIdx + 1)}
                            </p>
                          );
                        }
                        return <p key={pIdx}>{para}</p>;
                      })}
                    </div>

                    {sec.code && (
                      <pre className="mt-4 p-4 rounded-xl bg-slate-900 text-slate-100 text-xs font-mono overflow-x-auto leading-relaxed border border-slate-800">
                        {sec.code}
                      </pre>
                    )}
                  </section>
                ))}

                {/* Interactive Slide Quick Checks */}
                <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 p-6 shadow-sm">
                  <h3 className="text-lg font-bold mb-4 flex items-center gap-2">
                    <Lightbulb className="w-5 h-5 text-amber-500" />
                    Lecture {activeLecture.number} Quick Checks (Click to Reveal)
                  </h3>
                  <div className="space-y-3">
                    {activeLecture.quickChecks.map((qc, i) => {
                      const key = `${activeLecture.id}-${i}`;
                      const isOpen = !!revealedChecks[key];
                      return (
                        <div
                          key={key}
                          className="rounded-xl border border-slate-200 dark:border-slate-800 overflow-hidden"
                        >
                          <button
                            onClick={() => toggleQuickCheck(key)}
                            className="w-full text-left p-4 flex items-center justify-between gap-3 bg-slate-50 dark:bg-slate-800/40 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
                          >
                            <span className="text-sm font-semibold text-slate-800 dark:text-slate-200">
                              Q{i + 1}: {qc.q}
                            </span>
                            {isOpen ? (
                              <ChevronDown className="w-4 h-4 shrink-0 text-indigo-500" />
                            ) : (
                              <ChevronRight className="w-4 h-4 shrink-0 text-slate-400" />
                            )}
                          </button>
                          {isOpen && (
                            <div className="p-4 text-sm text-slate-700 dark:text-slate-300 bg-white dark:bg-slate-900 border-t border-slate-200 dark:border-slate-800">
                              <span className="font-bold text-emerald-600 dark:text-emerald-400 mr-1.5">
                                Answer:
                              </span>
                              {qc.a}
                            </div>
                          )}
                        </div>
                      );
                    })}
                  </div>
                </div>

                {/* Prev / Next Lecture Navigation */}
                <div className="flex items-center justify-between pt-2">
                  {LECTURES.findIndex((l) => l.id === activeLectureId) > 0 ? (
                    <button
                      onClick={() => {
                        const prevIdx = LECTURES.findIndex((l) => l.id === activeLectureId) - 1;
                        setActiveLectureId(LECTURES[prevIdx].id);
                        window.scrollTo({ top: 0, behavior: 'smooth' });
                      }}
                      className="px-4 py-2.5 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 text-sm font-semibold hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
                    >
                      ← Lecture {activeLecture.number - 1}
                    </button>
                  ) : (
                    <div />
                  )}

                  {LECTURES.findIndex((l) => l.id === activeLectureId) < LECTURES.length - 1 && (
                    <button
                      onClick={() => {
                        const nextIdx = LECTURES.findIndex((l) => l.id === activeLectureId) + 1;
                        setActiveLectureId(LECTURES[nextIdx].id);
                        window.scrollTo({ top: 0, behavior: 'smooth' });
                      }}
                      className="px-4 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-semibold flex items-center gap-1.5 transition-colors shadow-sm"
                    >
                      Next: Lecture {activeLecture.number + 1}
                      <ArrowRight className="w-4 h-4" />
                    </button>
                  )}
                </div>
              </main>
            </div>
          )}

          {/* ============================================================== */}
          {/* TAB 2: END-SEM WRITTEN EXAM QUESTION BANK (NON-MCQ)            */}
          {/* ============================================================== */}
          {activeTab === 'exam' && (
            <div className="space-y-6">
              {/* Exam Header & Progress */}
              <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 p-6 shadow-sm">
                <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
                  <div>
                    <div className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-indigo-600 dark:text-indigo-400 mb-1">
                      <GraduationCap className="w-4 h-4" />
                      Subjective Written Exam Prep (Zero MCQs)
                    </div>
                    <h2 className="text-2xl font-extrabold tracking-tight">
                      End-Semester Written Question Bank & Model Solutions
                    </h2>
                    <p className="text-sm text-slate-600 dark:text-slate-400 mt-1">
                      14 high-yield IIT-level written questions covering ER/EER modelling, SQL mapping, connection traps, Armstrong proofs, closure, minimal cover, 3NF synthesis, BCNF, and 4NF.
                    </p>
                  </div>

                  <div className="flex items-center gap-3 bg-slate-50 dark:bg-slate-800/60 px-4 py-3 rounded-xl border border-slate-200 dark:border-slate-700 shrink-0">
                    <Award className="w-7 h-7 text-amber-500" />
                    <div>
                      <div className="text-xs font-medium text-slate-500 dark:text-slate-400">
                        Mastery Progress
                      </div>
                      <div className="text-lg font-extrabold">
                        {masteredCount} / {EXAM_QUESTIONS.length}{' '}
                        <span className="text-xs font-normal text-slate-500">mastered</span>
                      </div>
                    </div>
                  </div>
                </div>

                {/* Search & Category Filter */}
                <div className="mt-5 flex flex-col sm:flex-row gap-3">
                  <div className="relative flex-1">
                    <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                    <input
                      type="text"
                      value={searchQuery}
                      onChange={(e) => setSearchQuery(e.target.value)}
                      placeholder="Search questions (e.g., BCNF, Fan Trap, Minimal Cover, ISA, 4NF)..."
                      className="w-full pl-10 pr-4 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
                    />
                  </div>
                  <div className="flex gap-2">
                    <button
                      onClick={() => {
                        const allOpen = {};
                        EXAM_QUESTIONS.forEach((q) => (allOpen[q.id] = true));
                        setExpandedSolutions(allOpen);
                      }}
                      className="px-3.5 py-2 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-semibold hover:bg-slate-100 dark:hover:bg-slate-800 flex items-center gap-1.5"
                    >
                      <Eye className="w-3.5 h-3.5" /> Show All Solutions
                    </button>
                    <button
                      onClick={() => setExpandedSolutions({})}
                      className="px-3.5 py-2 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-semibold hover:bg-slate-100 dark:hover:bg-slate-800 flex items-center gap-1.5"
                    >
                      <EyeOff className="w-3.5 h-3.5" /> Hide All
                    </button>
                  </div>
                </div>

                {/* Filter Pills */}
                <div className="mt-4 flex flex-wrap gap-2">
                  {examCategories.map((cat) => (
                    <button
                      key={cat}
                      onClick={() => setExamFilter(cat)}
                      className={`px-3 py-1.5 rounded-full text-xs font-semibold transition-colors ${
                        examFilter === cat
                          ? 'bg-indigo-600 text-white'
                          : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-700'
                      }`}
                    >
                      {cat}
                    </button>
                  ))}
                </div>
              </div>

              {/* Question Cards */}
              <div className="space-y-4">
                {filteredQuestions.map((q, idx) => {
                  const showSol = !!expandedSolutions[q.id];
                  const showHint = !!expandedHints[q.id];
                  const isMastered = !!masteredQuestions[q.id];

                  return (
                    <article
                      key={q.id}
                      className={`bg-white dark:bg-slate-900 rounded-2xl border transition-all shadow-sm overflow-hidden ${
                        isMastered
                          ? 'border-emerald-300 dark:border-emerald-800/70'
                          : 'border-slate-200 dark:border-slate-800'
                      }`}
                    >
                      <div className="p-6">
                        {/* Meta Row */}
                        <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
                          <div className="flex flex-wrap items-center gap-2">
                            <span className="px-2.5 py-1 rounded-lg bg-slate-900 dark:bg-slate-100 text-white dark:text-slate-900 text-xs font-bold">
                              Q{idx + 1}
                            </span>
                            <span className="px-2.5 py-1 rounded-lg bg-indigo-50 dark:bg-indigo-950/60 text-indigo-700 dark:text-indigo-300 text-xs font-semibold">
                              {q.lecture}
                            </span>
                            <span className="px-2.5 py-1 rounded-lg bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 text-xs font-medium">
                              {q.category}
                            </span>
                            <span className="px-2.5 py-1 rounded-lg bg-amber-100 dark:bg-amber-900/30 text-amber-800 dark:text-amber-300 text-xs font-bold">
                              {q.marks} Marks
                            </span>
                            <span
                              className={`px-2.5 py-1 rounded-lg text-xs font-semibold ${
                                q.difficulty === 'Exam Favorite'
                                  ? 'bg-rose-100 dark:bg-rose-900/30 text-rose-700 dark:text-rose-300'
                                  : q.difficulty === 'Tricky / High-Yield'
                                  ? 'bg-purple-100 dark:bg-purple-900/30 text-purple-700 dark:text-purple-300'
                                  : 'bg-emerald-100 dark:bg-emerald-900/30 text-emerald-700 dark:text-emerald-300'
                              }`}
                            >
                              {q.difficulty}
                            </span>
                          </div>

                          <button
                            onClick={() => toggleMastered(q.id)}
                            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold border transition-colors ${
                              isMastered
                                ? 'bg-emerald-50 dark:bg-emerald-950/40 border-emerald-300 dark:border-emerald-700 text-emerald-700 dark:text-emerald-300'
                                : 'border-slate-200 dark:border-slate-700 text-slate-500 hover:bg-slate-50 dark:hover:bg-slate-800'
                            }`}
                          >
                            <CheckSquare className="w-3.5 h-3.5" />
                            {isMastered ? 'Mastered' : 'Mark Mastered'}
                          </button>
                        </div>

                        {/* Question Text */}
                        <div className="text-sm sm:text-base font-medium text-slate-900 dark:text-slate-100 whitespace-pre-line leading-relaxed">
                          {q.question}
                        </div>

                        {/* Action Buttons */}
                        <div className="mt-5 flex flex-wrap items-center gap-2.5">
                          <button
                            onClick={() => toggleSolution(q.id)}
                            className={`px-4 py-2 rounded-xl text-xs font-semibold flex items-center gap-1.5 transition-colors ${
                              showSol
                                ? 'bg-slate-200 dark:bg-slate-800 text-slate-800 dark:text-slate-200'
                                : 'bg-indigo-600 hover:bg-indigo-700 text-white shadow-sm'
                            }`}
                          >
                            {showSol ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
                            {showSol ? 'Hide Model Solution' : 'View Step-by-Step Solution'}
                          </button>

                          <button
                            onClick={() => toggleHint(q.id)}
                            className="px-4 py-2 rounded-xl border border-amber-200 dark:border-amber-800/60 bg-amber-50/70 dark:bg-amber-950/20 text-amber-800 dark:text-amber-300 text-xs font-semibold flex items-center gap-1.5 hover:bg-amber-100/70 dark:hover:bg-amber-950/40 transition-colors"
                          >
                            <Lightbulb className="w-3.5 h-3.5" />
                            {showHint ? 'Hide Grading Hints' : 'Exam Hints / Rubric'}
                          </button>
                        </div>

                        {/* Hints Box */}
                        {showHint && (
                          <div className="mt-4 p-4 rounded-xl bg-amber-50/80 dark:bg-amber-950/20 border border-amber-200 dark:border-amber-800/50">
                            <p className="text-xs font-bold uppercase tracking-wider text-amber-700 dark:text-amber-400 mb-2">
                              What the Examiner Looks For:
                            </p>
                            <ul className="list-disc pl-5 space-y-1 text-sm text-amber-950 dark:text-amber-200">
                              {q.hints.map((h, i) => (
                                <li key={i}>{h}</li>
                              ))}
                            </ul>
                          </div>
                        )}
                      </div>

                      {/* Expandable Written Solution */}
                      {showSol && (
                        <div className="px-6 py-5 bg-slate-50 dark:bg-slate-950/60 border-t border-slate-200 dark:border-slate-800 text-slate-700 dark:text-slate-300">
                          <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-emerald-600 dark:text-emerald-400 mb-3">
                            <CheckCircle2 className="w-4 h-4" />
                            Full Model Written Solution
                          </div>
                          <SolutionRenderer text={q.solution} />
                        </div>
                      )}
                    </article>
                  );
                })}
              </div>
            </div>
          )}

          {/* ============================================================== */}
          {/* TAB 3: INTERACTIVE ATTRIBUTE CLOSURE & CANDIDATE KEY SOLVER    */}
          {/* ============================================================== */}
          {activeTab === 'tools' && (
            <div className="space-y-6">
              <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 p-6 shadow-sm">
                <div className="flex items-center gap-2 text-indigo-600 dark:text-indigo-400 text-xs font-bold uppercase tracking-wider mb-1">
                  <Calculator className="w-4 h-4" />
                  Interactive Normalization Lab
                </div>
                <h2 className="text-2xl font-extrabold tracking-tight">
                  Attribute Closure (X⁺) & Candidate Key Finder
                </h2>
                <p className="text-sm text-slate-600 dark:text-slate-400 mt-1">
                  Enter any relation’s single-letter attributes and Functional Dependencies to verify your written exam solutions step by step.
                </p>

                {/* Preset Buttons */}
                <div className="mt-4 flex flex-wrap items-center gap-2">
                  <span className="text-xs font-semibold text-slate-500">Load Slide Exercise:</span>
                  {CLOSURE_PRESETS.map((p, idx) => (
                    <button
                      key={idx}
                      onClick={() => {
                        setCalcAttrs(p.attrs);
                        setCalcFds(p.fds);
                        setCalcQuery(p.query);
                      }}
                      className="px-3 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-indigo-100 dark:hover:bg-indigo-900/40 text-xs font-semibold text-slate-700 dark:text-slate-200 transition-colors"
                    >
                      {p.name}
                    </button>
                  ))}
                </div>

                {/* Inputs Grid */}
                <div className="mt-5 grid grid-cols-1 md:grid-cols-3 gap-4">
                  <div>
                    <label className="block text-xs font-bold uppercase tracking-wider text-slate-500 mb-1.5">
                      Relation Attributes R
                    </label>
                    <input
                      type="text"
                      value={calcAttrs}
                      onChange={(e) => setCalcAttrs(e.target.value)}
                      placeholder="e.g. A,B,C,D,E"
                      className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 font-mono text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-bold uppercase tracking-wider text-slate-500 mb-1.5">
                      Functional Dependencies (F)
                    </label>
                    <input
                      type="text"
                      value={calcFds}
                      onChange={(e) => setCalcFds(e.target.value)}
                      placeholder="e.g. A->BC, CD->E, B->D"
                      className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 font-mono text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-bold uppercase tracking-wider text-slate-500 mb-1.5">
                      Compute Closure For (X)
                    </label>
                    <input
                      type="text"
                      value={calcQuery}
                      onChange={(e) => setCalcQuery(e.target.value)}
                      placeholder="e.g. AC"
                      className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 font-mono text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
                    />
                  </div>
                </div>
              </div>

              {/* Output Results */}
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                {/* Closure Trace Card */}
                <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 p-6 shadow-sm">
                  <div className="flex items-center justify-between mb-4">
                    <h3 className="font-bold text-base flex items-center gap-2">
                      <Play className="w-4 h-4 text-indigo-500" />
                      Step-by-Step Closure Trace
                    </h3>
                    <span
                      className={`px-2.5 py-1 rounded-full text-xs font-bold ${
                        calcResults.isSuperkey
                          ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-300'
                          : 'bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-300'
                      }`}
                    >
                      {calcResults.isSuperkey ? '✓ Superkey of R' : 'Not a Superkey'}
                    </span>
                  </div>

                  <div className="p-4 rounded-xl bg-indigo-50/60 dark:bg-indigo-950/30 border border-indigo-100 dark:border-indigo-900/50 mb-4 font-mono text-sm">
                    <span className="font-bold text-indigo-700 dark:text-indigo-300">
                      ({calcResults.queryAttrs.join('') || '∅'})⁺ =
                    </span>{' '}
                    <span className="font-extrabold text-slate-900 dark:text-white">
                      {'{' + calcResults.closure.join(', ') + '}'}
                    </span>
                  </div>

                  <ol className="space-y-2 text-xs sm:text-sm font-mono text-slate-700 dark:text-slate-300">
                    {calcResults.steps.map((st, i) => (
                      <li
                        key={i}
                        className="p-2.5 rounded-lg bg-slate-50 dark:bg-slate-800/50 border border-slate-200/70 dark:border-slate-800"
                      >
                        <span className="text-slate-400 mr-2">{i + 1}.</span>
                        {st}
                      </li>
                    ))}
                  </ol>
                </div>

                {/* Candidate Keys & Prime Attributes Card */}
                <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 p-6 shadow-sm space-y-5">
                  <h3 className="font-bold text-base flex items-center gap-2">
                    <GitBranch className="w-4 h-4 text-violet-500" />
                    Candidate Keys & Attribute Classification
                  </h3>

                  <div>
                    <p className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2">
                      All Candidate Keys ({calcResults.candidateKeys.length})
                    </p>
                    <div className="flex flex-wrap gap-2">
                      {calcResults.candidateKeys.length > 0 ? (
                        calcResults.candidateKeys.map((ck, i) => (
                          <span
                            key={i}
                            className="px-3.5 py-1.5 rounded-xl bg-violet-100 dark:bg-violet-900/40 text-violet-800 dark:text-violet-200 font-mono font-bold text-sm border border-violet-200 dark:border-violet-800"
                          >
                            {ck.join('')}
                          </span>
                        ))
                      ) : (
                        <span className="text-xs text-slate-500">Enter up to 10 attributes to compute keys.</span>
                      )}
                    </div>
                  </div>

                  <div className="grid grid-cols-2 gap-4">
                    <div className="p-4 rounded-xl bg-emerald-50/70 dark:bg-emerald-950/20 border border-emerald-200 dark:border-emerald-900/50">
                      <p className="text-xs font-bold uppercase tracking-wider text-emerald-700 dark:text-emerald-400 mb-1">
                        Prime Attributes
                      </p>
                      <p className="font-mono font-bold text-sm text-slate-900 dark:text-white">
                        {calcResults.primeAttrs.length ? `{ ${calcResults.primeAttrs.join(', ')} }` : '∅'}
                      </p>
                    </div>

                    <div className="p-4 rounded-xl bg-slate-100 dark:bg-slate-800/50 border border-slate-200 dark:border-slate-700">
                      <p className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-1">
                        Non-Prime Attributes
                      </p>
                      <p className="font-mono font-bold text-sm text-slate-900 dark:text-white">
                        {calcResults.nonPrimeAttrs.length ? `{ ${calcResults.nonPrimeAttrs.join(', ')} }` : '∅ (None)'}
                      </p>
                    </div>
                  </div>

                  <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/40 border border-slate-200 dark:border-slate-800 text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
                    <strong>Exam Tip:</strong> If <em>Non-Prime Attributes = ∅</em> (every attribute is prime), the relation is automatically in <strong>3NF</strong>! You only need to check <strong>BCNF</strong> (is every non-trivial FD’s LHS a superkey?).
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* ============================================================== */}
          {/* TAB 4: MASTER CHEAT SHEETS (LAST-NIGHT REVISION)               */}
          {/* ============================================================== */}
          {activeTab === 'cheatsheet' && (
            <div className="space-y-6">
              <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 p-6 shadow-sm">
                <h2 className="text-2xl font-extrabold tracking-tight">
                  Module II Master Cheat Sheets
                </h2>
                <p className="text-sm text-slate-600 dark:text-slate-400 mt-1">
                  All quick-reference tables, mapping rules, FD tests, and normal form conditions from Lectures 13–18 on one page.
                </p>
              </div>

              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                {/* Table 1: ER → Relational Mapping */}
                <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 p-5 shadow-sm overflow-x-auto">
                  <h3 className="font-bold text-base mb-3 text-indigo-600 dark:text-indigo-400">
                    1. ER → Relational Mapping Rules (Lec 14)
                  </h3>
                  <table className="w-full text-xs sm:text-sm text-left border-collapse">
                    <thead>
                      <tr className="border-b border-slate-200 dark:border-slate-700 text-slate-500">
                        <th className="py-2 pr-3">ER Construct</th>
                        <th className="py-2">Relational Mapping</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                      <tr><td className="py-2 pr-3 font-semibold">Strong Entity</td><td className="py-2">Table with simple attrs (flatten composite); its PK.</td></tr>
                      <tr><td className="py-2 pr-3 font-semibold">Weak Entity</td><td className="py-2">Table with owner PK (FK) + discriminator as composite PK.</td></tr>
                      <tr><td className="py-2 pr-3 font-semibold">Multivalued Attr</td><td className="py-2">New table: (Owner PK [FK], value) — both form PK.</td></tr>
                      <tr><td className="py-2 pr-3 font-semibold">1:1 Relationship</td><td className="py-2">FK on total-participation side (or separate table if both partial).</td></tr>
                      <tr><td className="py-2 pr-3 font-semibold">1:N Relationship</td><td className="py-2">NO new table; put "1" side PK as FK on the "N" side.</td></tr>
                      <tr><td className="py-2 pr-3 font-semibold">M:N Relationship</td><td className="py-2">New junction table with both PKs (FKs) + rel attrs.</td></tr>
                      <tr><td className="py-2 pr-3 font-semibold">ISA Hierarchy</td><td className="py-2">A (Super+Sub: always safe), B (Sub only: d+total), C (1 table: few attrs).</td></tr>
                    </tbody>
                  </table>
                </div>

                {/* Table 2: FD Quick Tests */}
                <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 p-5 shadow-sm overflow-x-auto">
                  <h3 className="font-bold text-base mb-3 text-violet-600 dark:text-violet-400">
                    2. Functional Dependency Tests (Lec 16)
                  </h3>
                  <table className="w-full text-xs sm:text-sm text-left border-collapse">
                    <thead>
                      <tr className="border-b border-slate-200 dark:border-slate-700 text-slate-500">
                        <th className="py-2 pr-3">Question</th>
                        <th className="py-2">Exact Formal Test</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                      <tr><td className="py-2 pr-3 font-semibold">Is X → Y implied by F?</td><td className="py-2 font-mono">Y ⊆ X⁺ (under F)</td></tr>
                      <tr><td className="py-2 pr-3 font-semibold">Is X a Superkey?</td><td className="py-2 font-mono">X⁺ = all attributes of R</td></tr>
                      <tr><td className="py-2 pr-3 font-semibold">Is X a Candidate Key?</td><td className="py-2">Superkey AND no proper subset is a superkey</td></tr>
                      <tr><td className="py-2 pr-3 font-semibold">Is a ∈ X extraneous in X → Y?</td><td className="py-2 font-mono">Y ⊆ (X − {'{a}'})⁺ under current F</td></tr>
                      <tr><td className="py-2 pr-3 font-semibold">Is FD f (X → Y) redundant?</td><td className="py-2 font-mono">Y ⊆ X⁺ under (F − {'{f}'})</td></tr>
                      <tr><td className="py-2 pr-3 font-semibold">Binary Lossless Join?</td><td className="py-2 font-mono">(R₁ ∩ R₂) → R₁  OR  (R₁ ∩ R₂) → R₂ in F⁺</td></tr>
                    </tbody>
                  </table>
                </div>

                {/* Table 3: Normal Forms Ladder */}
                <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 p-5 shadow-sm overflow-x-auto">
                  <h3 className="font-bold text-base mb-3 text-rose-600 dark:text-rose-400">
                    3. Normal Forms Comparison (Lec 17 & 18)
                  </h3>
                  <table className="w-full text-xs sm:text-sm text-left border-collapse">
                    <thead>
                      <tr className="border-b border-slate-200 dark:border-slate-700 text-slate-500">
                        <th className="py-2 pr-3">Form</th>
                        <th className="py-2 pr-3">Condition / Forbids</th>
                        <th className="py-2">Guarantees</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                      <tr><td className="py-2 pr-3 font-bold">1NF</td><td className="py-2 pr-3">Atomic values only (no lists/sets).</td><td className="py-2">Relational baseline</td></tr>
                      <tr><td className="py-2 pr-3 font-bold">2NF</td><td className="py-2 pr-3">No partial dep (non-prime on part of key).</td><td className="py-2">Auto if single-attr key</td></tr>
                      <tr><td className="py-2 pr-3 font-bold">3NF</td><td className="py-2 pr-3">Every non-trivial FD: LHS superkey OR RHS prime.</td><td className="py-2">Lossless + Dep-Preserving</td></tr>
                      <tr><td className="py-2 pr-3 font-bold">BCNF</td><td className="py-2 pr-3">Every non-trivial FD: LHS is a superkey.</td><td className="py-2">Lossless; may lose Dep-Pres.</td></tr>
                      <tr><td className="py-2 pr-3 font-bold">4NF</td><td className="py-2 pr-3">Every non-trivial MVD: LHS is a superkey.</td><td className="py-2">No cross-product redundancy</td></tr>
                    </tbody>
                  </table>
                </div>

                {/* Table 4: Design Heuristics & Traps */}
                <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 p-5 shadow-sm overflow-x-auto">
                  <h3 className="font-bold text-base mb-3 text-teal-600 dark:text-teal-400">
                    4. Design Heuristics & Pitfalls (Lec 15)
                  </h3>
                  <ul className="space-y-2 text-xs sm:text-sm text-slate-700 dark:text-slate-300">
                    <li className="flex items-start gap-2">
                      <AlertTriangle className="w-4 h-4 text-amber-500 shrink-0 mt-0.5" />
                      <span><strong>Fan Trap:</strong> Two 1:N fanning out → ambiguous joins → Fix: direct relationship.</span>
                    </li>
                    <li className="flex items-start gap-2">
                      <AlertTriangle className="w-4 h-4 text-rose-500 shrink-0 mt-0.5" />
                      <span><strong>Chasm Trap:</strong> Optional participation breaks path → missing rows → Fix: direct relationship.</span>
                    </li>
                    <li className="flex items-start gap-2">
                      <CheckCircle2 className="w-4 h-4 text-teal-500 shrink-0 mt-0.5" />
                      <span><strong>Abstract vs. Physical:</strong> Separate Title from Copy; Product from Serialized Unit.</span>
                    </li>
                    <li className="flex items-start gap-2">
                      <CheckCircle2 className="w-4 h-4 text-teal-500 shrink-0 mt-0.5" />
                      <span><strong>Repeating Pair:</strong> If (Member, Copy) repeats over time → promote to strong entity <code>loan(loan_id)</code>.</span>
                    </li>
                    <li className="flex items-start gap-2">
                      <CheckCircle2 className="w-4 h-4 text-teal-500 shrink-0 mt-0.5" />
                      <span><strong>Fixed Set vs. Growing Set:</strong> Small fixed domain → <code>CHECK</code>; growing or has attrs → Lookup Table.</span>
                    </li>
                  </ul>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* FOOTER */}
        <footer className="border-t border-slate-200 dark:border-slate-800 py-5 text-center text-xs text-slate-500 dark:text-slate-400">
          CSL303 / MAL505 — Database Management Systems • Module II Complete Revision & End-Sem Written Prep
        </footer>
      </div>
    </div>
  );
}