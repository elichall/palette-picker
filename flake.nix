{
  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";

  outputs =
    { self, nixpkgs }:
    let
      system = "x86_64-linux";
      pkgs = nixpkgs.legacyPackages.${system};
    in
    {
      devShells.${system}.default = pkgs.mkShell {
        packages = with pkgs; [
          python3
          python3Packages.numpy
          python3Packages.scipy
          python3Packages.scikit-image
          python3Packages.pot
          python3Packages.pytest
          python3Packages.ruff
        ];
        shellHook = ''
          export PYTHONPATH="''${PYTHONPATH:+''${PYTHONPATH}:}$PWD/src"
        '';
      };
    };
}
