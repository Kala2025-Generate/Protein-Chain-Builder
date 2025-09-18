# 🧬 Protein Chain Builder v2.0

A fast, intuitive Streamlit app for building protein constructs by uploading fragment libraries and drag-dropping sequences into chains.

## Features

✅ **File Upload & Auto-Detection**
- Supports CSV and Excel files (.csv, .xlsx, .xls)
- Auto-detects fragment name and sequence columns
- Fast parsing with optional pyarrow backend

✅ **Data Validation & Cleaning**
- Strict mode: Only standard 20 amino acids (ACDEFGHIKLMNPQRSTVWY)
- Lenient mode: Allows ambiguous residues (X, B, Z, U, O)
- Automatic whitespace trimming and empty row removal
- Downloadable rejected rows report

✅ **Fragment Library Browser**
- Search by fragment name or sequence
- Length filters (min/max)
- Paginated display for 10k+ fragments
- Quick fragment preview with tooltips

✅ **Construct Builder**
- Add fragments from library
- Reorder with up/down arrows (drag-drop fallback)
- Remove individual fragments or clear all
- Live sequence concatenation preview

✅ **Multiple Constructs Support**
- Save current construct to library
- Start new constructs while keeping saved ones
- Manage multiple designs in one session

✅ **Advanced Export Options**
- **Constructs CSV**: One row per construct with metadata
- **Component Mapping CSV**: Long format with fragment details
- Include current unsaved construct in exports
- Downloadable rejected rows from validation

✅ **Performance Optimized**
- File parsing cache (by content hash + columns)
- Handles 10,000+ fragments responsively
- Vectorized operations with pandas/numpy
- Memory-efficient data structures

✅ **Professional UI**
- 3-column responsive layout (Library | Builder | Output)
- Custom CSS styling with hover effects
- Status bar with real-time fragment count
- Quick start guide and tooltips
- Dark mode compatible

## Quick Start

1. **Upload** your CSV/Excel file with fragment data
2. **Map columns** to identify names and sequences  
3. **Search & Add** fragments to your construct builder
4. **Reorder** fragments using up/down arrows
5. **Save constructs** and **Export to CSV**

## Installation

### Local Development
```bash
pip install -r requirements.txt
streamlit run app.py
```

### 🌐 Online Deployment
**Deploy for free on Streamlit Cloud:**
1. Upload this folder to GitHub
2. Go to https://share.streamlit.io/
3. Connect your GitHub repo
4. Set main file to `app.py`
5. Deploy!

See `DEPLOYMENT.md` for detailed deployment instructions.

## File Format

Your input file should contain:
- **Fragment names**: `fragment_name`, `name`, `protein_name`, `id`, or `label`
- **Sequences**: `sequence`, `aa_sequence`, `aa`, or `seq`

Example:
```csv
fragment_name,sequence
Signal_Peptide,MKLLILTCLVAAVC
Domain_A,ACDEFGHIKLMNPQRSTVWY
Linker_1,GGGGS
Domain_B,STVIMNPQRDEFGHKLACWY
```

## Export Formats

### Constructs CSV
- `construct_name`: User-defined name
- `concatenated_sequence`: Full amino acid sequence
- `length`: Total sequence length
- `fragment_count`: Number of fragments
- `fragment_names_joined`: Fragment names separated by "|"
- `created_at`: Timestamp

### Component Mapping CSV  
- `construct_name`: Reference to parent construct
- `position_index`: Order in construct (0-based)
- `fragment_name`: Individual fragment name
- `fragment_sequence`: Fragment sequence
- `fragment_length`: Fragment length

## Advanced Features

- **Sequence Statistics**: Length, composition %, isoelectric point estimate
- **Data Quality Reports**: Invalid rows with rejection reasons
- **Caching**: File parsing cached by content hash for instant re-loads
- **Batch Operations**: Add multiple constructs in one session
- **Copy Sequences**: Click-to-copy concatenated sequences

## Technical Specifications

- **Max fragments**: 10,000+ (tested)
- **File size**: Up to 50MB recommended
- **Supported formats**: CSV, XLSX, XLS
- **Memory usage**: Optimized for large datasets
- **Response time**: <2s for most operations

---

Built with ❤️ using Streamlit, Pandas, and NumPy

