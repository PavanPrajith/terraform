import asyncio
from typing import Annotated
from dagger import DefaultPath, check, function, object_type
from dagger_clients.core import Directory, core

LAYERS = ["base", "layer0"]


@object_type
class Infra:
    @function
    async def tf_validate(self, repo: Directory, layer: str) -> str:
        """Runs terraform fmt and validate in the official HashiCorp image."""
        client = core()
        plugin_cache = client.cache_volume(f"tf-plugin-cache-{layer}")

        return await (
            client.container()
            .from_("hashicorp/terraform:1.9")
            .with_directory("/workspace", repo)
            .with_workdir(f"/workspace/layer/{layer}")
            .with_env_variable("TF_PLUGIN_CACHE_DIR", "/root/.terraform.d/plugin-cache")
            .with_mounted_cache("/root/.terraform.d/plugin-cache", plugin_cache)
            .with_exec(["terraform", "init", "-backend=false", "-input=false"])
            .with_exec(["terraform", "fmt", "-check"])
            .with_exec(["terraform", "validate"])
            .stdout()
        )

    @function
    async def lint(self, repo: Directory, layer: str) -> str:
        """Runs TFLint in its official container without installing Go/TFLint locally."""
        client = core()
        tflint_cache = client.cache_volume(f"tflint-plugin-cache-{layer}")

        return await (
            client.container()
            .from_("ghcr.io/terraform-linters/tflint:v0.54.0")
            .with_directory("/workspace", repo)
            .with_workdir(f"/workspace/layer/{layer}")
            .with_env_variable("TFLINT_PLUGIN_DIR", "/root/.tflint.d/plugins")
            .with_mounted_cache("/root/.tflint.d/plugins", tflint_cache)
            .with_exec(["tflint", "--init", "--config=/workspace/layer/.tflint.hcl"])
            .with_exec(["tflint", "--config=/workspace/layer/.tflint.hcl", "--format=compact"])
            .stdout()
        )

    @function
    async def security_scan(self, repo: Directory, layer: str) -> str:
        """Runs Checkov security & compliance scanning in its official Python image."""
        return await (
            core()
            .container()
            .from_("bridgecrew/checkov:latest")
            .with_directory("/workspace", repo)
            .with_workdir(f"/workspace/layer/{layer}")
            .with_exec(
                [
                    "checkov",
                    "-d",
                    ".",
                    "--framework",
                    "terraform",
                    "--compact",
                    "--quiet",
                ]
            )
            .stdout()
        )

    @check
    @function
    async def check_all(
        self,
        repo: Annotated[Directory, DefaultPath("../../..")],
    ) -> None:
        """
        Orchestrates Terraform Validate, TFLint, and Checkov in parallel
        across all infrastructure layers (base & layer0).
        """
        tasks = []
        labels = []

        for layer in LAYERS:
            tasks.append(self.tf_validate(repo, layer))
            labels.append(f"[{layer}] Terraform Fmt & Validate")

            tasks.append(self.lint(repo, layer))
            labels.append(f"[{layer}] TFLint")

            tasks.append(self.security_scan(repo, layer))
            labels.append(f"[{layer}] Checkov Security Scan")

        results = await asyncio.gather(*tasks)

        for label, output in zip(labels, results):
            print(f"=== {label}: PASSED ===\n{output.strip()}\n")