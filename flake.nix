{
  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";

  outputs =
    { self, nixpkgs }:
    let
      forAllSystems = nixpkgs.lib.genAttrs [
        "x86_64-linux"
        "aarch64-linux"
        "x86_64-darwin"
        "aarch64-darwin"
      ];
    in
    {
      packages = forAllSystems (
        system:
        let
          pkgs = nixpkgs.legacyPackages.${system};
          pythonDeps = with pkgs.python3Packages; [
            numpy
            scipy
            scikit-image
            pot
          ];
        in
        {
          default = pkgs.python3Packages.buildPythonApplication {
            pname = "palette-picker";
            version = "0.1.0";
            src = self;
            pyproject = true;
            nativeBuildInputs = [
              pkgs.python3Packages.setuptools
              pkgs.python3Packages.wheel
            ];
            propagatedBuildInputs = pythonDeps;
            doCheck = false;
            pythonImportsCheck = [ "palette_picker" ];
            meta = {
              mainProgram = "palette-picker";
              platforms = pkgs.lib.platforms.all;
            };
          };
        }
      );

      devShells = forAllSystems (
        system:
        let
          pkgs = nixpkgs.legacyPackages.${system};
          pythonDeps = with pkgs.python3Packages; [
            numpy
            scipy
            scikit-image
            pot
          ];
        in
        {
          default = pkgs.mkShell {
            packages = pythonDeps ++ [
              pkgs.python3Packages.pytest
              pkgs.python3Packages.ruff
            ];
            shellHook = ''
              export PYTHONPATH="''${PYTHONPATH:+''${PYTHONPATH}:}$PWD/src"
            '';
          };
        }
      );
    };
}
