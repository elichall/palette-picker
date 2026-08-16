# Palette Picker Project

## Objective
Create a Python script that takes a target list of colors and a repository of candidate palettes, and identifies the closest matching palette. The matching evaluates palettes as discrete point clouds within a perceptually uniform color space to preserve individual color identity and minimize perceptual error.

## Color Space Transformation

Convert all input RGB color arrays into the CIELAB (L*a*b*) color space. RGB is device-dependent and non-linear; CIELAB ensures that Euclidean distances mathematically correlate with human visual perception differences.

> Library Suggestion: skimage.color.rgb2lab (scikit-image). It handles vectorized NumPy
> arrays efficiently.

## Cost Matrix Generation

For a given candidate palette, generate a pairwise distance matrix between every color in the target list and every color in the candidate palette. The distance metric must be Euclidean distance within the L*a*b* space.

> Library Suggestion: scipy.spatial.distance.cdist

## Palette Distance Computation

Evaluate the overall similarity between the target list and the candidate palette using a set-to-set distance metric applied to the cost matrix, rather than spatial averaging (centroids).

- Equal Size Palettes (Bipartite Matching): Formulate the matching as a linear assignment problem to find the optimal 1:1 color pairing that minimizes the global sum of distances.

> Library Suggestion: scipy.optimize.linear_sum_assignment (implements the Hungarian  
> Algorithm).

- Variable Size Palettes (Hausdorff Distance): Measure the maximum distance from any point in the target set to its nearest neighbor in the candidate set.

> Library Suggestion: scipy.spatial.distance.directed_hausdorff.

- Distribution Matching (Earth Mover's Distance): If treating palettes as probability distributions of color, compute the minimum cost to transform one color distribution into the other.

> Library Suggestion: scipy.stats.wasserstein_distance (1D) or the pot (Python Optimal 
> Transport) library for multi-dimensional EMD.

## Search and Retrieval
Iterate computation steps 2 and 3 across the entire repository. Store the evaluated minimum cost for each target-candidate pair and return the palette index that satisfies the global minimum distance constraint. Vectorize the repository search using NumPy broadcasting where memory constraints permit.

## Ghostty Use Case
The long-term use case is matching arbitrary color assortments to Ghostty terminal emulator themes. Ghostty theme files are INI-style (`key = value`) config files, not JSON. The color-bearing keys are:

- `background`, `foreground`
- `cursor-color`, `cursor-text`
- `selection-background`, `selection-foreground`
- `palette = N=#RRGGBB` for ANSI colors (N = 0..255, typically 0-15)

When converting Ghostty themes to JSON for this project, represent each theme's colors (e.g. the 16 ANSI palette colors, or a superset including background/foreground) as a list of hex strings under a `colors` key. The target color list uses the same schema.

## Environment
The environment is nix managed using flakes, python libraries can be added to the nativeBuildInputes in the shell. The shell can be accessed by nix develop or for ease of use direnv exec <path_to_proj_root> $SHELL to enter the shell or direnv exec <path_to_proj_root> <command>
